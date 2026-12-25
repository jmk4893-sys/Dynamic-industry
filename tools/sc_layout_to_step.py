#!/usr/bin/env python3
"""플랜트 전체를 STEP 조립품으로 내보낸다.

입력
  layout.sc      SolidCraft 레이아웃 (원본 CAD: STEP import·box·cylinder·mesh)
  scene.json     뷰어에서 뽑은 현재 장면 (뷰어의 SIM.exportScene() + 인스턴스 위치·움직임 그룹·숨김 바디)
                 — 장식(상용 상세·안전·바닥·NG·비전)과 동적 그림의 월드 행렬·색 포함
출력
  STEP AP214, mm. 원본 CAD 는 B-rep 그대로(부품별 1회 저장 + 배치), 바디별 이름·색 유지.
  장식·동적 그림은 박스·원통·원뿔대 솔리드. 로봇 팔(원본이 삼각망)은 정점 군집으로 간략화한 다면체.

scene.json 만들기 (playwright, 뷰어 HTML 에서):
  SIM.playing=false; SIM.step(1/30);
  inst = instances(visible) → {c, label, m, groups}; comps → {name, names, g(바디별 그룹, 255 = 숨김)};
  scene = SIM.exportScene()

사용: python sc_layout_to_step.py layout.sc scene.json out.step --work work [--robot-cell 12]
"""
from __future__ import annotations
import argparse, json, pathlib, sys, time, zipfile
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sc_layout_to_3d as C  # read_step_solids, read_scmesh, step_solid_colours, num

from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeCone
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS_Compound
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDocStd import TDocStd_Document
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorSurf
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.Interface import Interface_Static
from OCP.IFSelect import IFSelect_RetDone

T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)


def trsf_from_colmajor(m):
    """열 기준 4x4 (WebGL) → (gp_Trsf, scale xyz). 회전은 가장 가까운 직교 행렬로."""
    M = np.array(m, float).reshape(4, 4).T
    R = M[:3, :3].copy(); t = M[:3, 3]
    s = np.linalg.norm(R, axis=0); s[s < 1e-9] = 1e-9
    R = R / s
    U, _, Vt = np.linalg.svd(R); R = U @ Vt
    if np.linalg.det(R) < 0: R[:, 2] *= -1
    tr = gp_Trsf()
    tr.SetValues(R[0, 0], R[0, 1], R[0, 2], t[0], R[1, 0], R[1, 1], R[1, 2], t[1], R[2, 0], R[2, 1], R[2, 2], t[2])
    return tr, s


def mesh_faces(P, T, cell):
    """정점 군집(격자 cell mm)으로 간략화한 삼각망 → 평면 삼각 면 묶음."""
    P = np.asarray(P, float); T = np.asarray(T, int).reshape(-1, 3)
    if cell > 0:
        key = np.floor(P / cell).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1)
        nc = inv.max() + 1; cen = np.zeros((nc, 3)); cnt = np.zeros(nc)
        np.add.at(cen, inv, P); np.add.at(cnt, inv, 1)
        P = cen / cnt[:, None]; T = inv[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        T = np.unique(np.sort(T, axis=1), axis=0) if len(T) else T
    comp = TopoDS_Compound(); bb = BRep_Builder(); bb.MakeCompound(comp); n = 0
    for a, b, c in T:
        pa, pb, pc = P[a], P[b], P[c]
        if np.linalg.norm(np.cross(pb - pa, pc - pa)) < 1e-6: continue
        f = BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakePolygon(gp_Pnt(*pa), gp_Pnt(*pb), gp_Pnt(*pc), True).Wire(), True)
        if f.IsDone(): bb.Add(comp, f.Face()); n += 1
    return comp, n


def build_component_shapes(sc_path, work, robot_cell):
    z = zipfile.ZipFile(sc_path)
    doc = json.loads(z.read("document.json"))
    appear = doc["appearances"]["bodies"]
    user_mats = {m["name"]: m["appearance"]["color"] for m in doc.get("user_materials", [])}
    materials = doc.get("materials", {})
    def colour(name, fallback=None):
        if name in appear: return tuple(c / 255 for c in appear[name]["color"])
        m = materials.get(name)
        if m in user_mats: return tuple(c / 255 for c in user_mats[m])
        return fallback or (0.7, 0.7, 0.7)
    comps = {c["id"]: c for c in doc["components"]}
    shapes = {cid: {} for cid in comps}
    ntri = 0
    for f in doc["features"]:
        if f.get("suppressed"): continue
        t = f["type"]
        if t == "import":
            blob = work / f["step_blob"]
            if not blob.exists():
                blob.parent.mkdir(parents=True, exist_ok=True); blob.write_bytes(z.read(f["step_blob"]))
            cols = C.step_solid_colours(blob.read_text(encoding="latin-1"))
            solids = C.read_step_solids(blob)
            for s, n in zip(solids, f["body_names"]):
                shapes[f["component"]][n] = [s, colour(n, cols.get(n))]
            log("CAD", comps[f["component"]]["name"], len(solids), "bodies")
        elif t == "mesh_import":
            for m in f["meshes"]:
                owner = doc["body_components"].get(m["name"], f["component"])
                P, N, T = C.read_scmesh(z.read(m["mesh_blob"]))
                comp, n = mesh_faces(P, T, robot_cell); ntri += n
                shapes[owner][m["name"]] = [comp, tuple(m["color"])]
            log("로봇 메시 간략화", ntri, "면")
        elif t in ("box", "cylinder"):
            if t == "box":
                s = BRepPrimAPI_MakeBox(gp_Pnt(*f["corner"]), C.num(f["length"]), C.num(f["width"]), C.num(f["height"])).Shape()
            else:
                s = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*f["base"]), gp_Dir(*f["axis"])), C.num(f["radius"]), C.num(f["height"])).Shape()
            if f["operation"] == "new_body":
                n = f["body_names"][0]; shapes[f["component"]][n] = [s, colour(n)]
            elif f["operation"] == "cut":
                for n in f["participants"]:
                    e = shapes[f["component"]][n]; e[0] = BRepAlgoAPI_Cut(e[0], s).Shape()
        elif t == "remove":
            for n in f["bodies"]:
                for d in shapes.values(): d.pop(n, None)
    hidden = set(doc["visibility"].get("hidden_bodies", []))
    return comps, shapes, hidden


def prim_solid(item):
    tr, s = trsf_from_colmajor(item["m"])
    sx, sy, sz = (float(v) for v in s)
    if min(sx, sy, sz) < 0.05: return None
    g = item.get("geo", "box")
    if g == "box":
        sh = BRepPrimAPI_MakeBox(gp_Pnt(-sx / 2, -sy / 2, -sz / 2), sx, sy, sz).Shape()
    else:
        r = (sx + sy) / 4; ax = gp_Ax2(gp_Pnt(0, 0, -sz / 2), gp_Dir(0, 0, 1))
        sh = (BRepPrimAPI_MakeCylinder(ax, r, sz) if g == "cyl" else BRepPrimAPI_MakeCone(ax, r, r * 0.34, sz)).Shape()
    return sh.Moved(TopLoc_Location(tr))


# 이름은 ASCII 로 쓴다 (STEP 은 Latin-1 기준이라 한글이 다른 CAD 에서 깨진다)
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sc"); ap.add_argument("scene"); ap.add_argument("out")
    ap.add_argument("--work", default="work"); ap.add_argument("--robot-cell", type=float, default=12.0)
    ap.add_argument("--no-dynamic", action="store_true", help="동적 그림(이송기·케이블 체인 등) 제외")
    a = ap.parse_args(argv)
    scene = json.loads(pathlib.Path(a.scene).read_text())
    comps, shapes, hidden = build_component_shapes(pathlib.Path(a.sc), pathlib.Path(a.work), a.robot_cell)

    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF")); app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    name = lambda lab, s: TDataStd_Name.Set_s(lab, TCollection_ExtendedString(s))
    qc = lambda c: Quantity_Color(float(c[0]), float(c[1]), float(c[2]), Quantity_TOC_RGB)
    root = st.NewShape(); name(root, "PV_RECYCLING_LINE_REV_G")

    # 원본 CAD: 부품 × 움직임 그룹 상태별로 한 번 만들고 배치
    variants, nbody = {}, 0
    for ins in scene["inst"]:
        cid = ins["c"]; meta = scene["comps"][str(cid)]
        d = shapes.get(cid) or {}
        G = ins["groups"]
        key_parts, bodies = [], []
        for n, g in zip(meta["names"], meta["g"]):
            if g == 255 or n in hidden or n not in d: continue
            gm = None
            if G is not None and 0 < g < 14:
                gm = G[g * 16:(g + 1) * 16]
                if np.allclose(np.array(gm).reshape(4, 4), np.eye(4), atol=1e-6): gm = None
            key_parts.append((n, None if gm is None else tuple(round(v, 3) for v in gm)))
            bodies.append((n, gm))
        if not bodies: continue
        key = (cid, tuple(key_parts))
        if key not in variants:
            comp = TopoDS_Compound(); bb = BRep_Builder(); bb.MakeCompound(comp); placed = []
            for n, gm in bodies:
                s = d[n][0]
                if gm is not None: s = s.Moved(TopLoc_Location(trsf_from_colmajor(gm)[0]))
                bb.Add(comp, s); placed.append((n, s, d[n][1]))
            lab = st.AddShape(comp, False)
            nv = sum(1 for k in variants if k[0] == cid)
            vname = meta["name"] + (f"_V{nv + 1}" if nv else "")
            name(lab, vname)
            for n, s, rgb in placed:
                sub = st.AddSubShape(lab, s)
                if not sub.IsNull(): name(sub, n); ct.SetColor(sub, qc(rgb), XCAFDoc_ColorSurf)
            variants[key] = lab; nbody += len(placed)
            log("부품", vname, len(placed), "bodies")
        cl = st.AddComponent(root, variants[key], TopLoc_Location(trsf_from_colmajor(ins["m"])[0]))
        name(cl, ins["label"] or meta["name"])

    # 설계 추가 부품 + 동적 장치 (t = 0 자세)
    groups = [("DESIGN_ADDITIONS_SAFETY_FLOOR_NG_VISION", scene["scene"]["decor"])]
    if not a.no_dynamic: groups.append(("DYNAMIC_EQUIPMENT_CARRIERS_CHAINS_ROLLERS_T0", scene["scene"]["draw"]))
    for gname, items in groups:
        comp = TopoDS_Compound(); bb = BRep_Builder(); bb.MakeCompound(comp); placed = []
        for i, it in enumerate(items):
            sh = prim_solid(it)
            if sh is None: continue
            bb.Add(comp, sh); placed.append((sh, it["c"], it.get("geo", "box"), i))
        lab = st.AddShape(comp, False); name(lab, gname)
        for sh, c, g, i in placed:
            sub = st.AddSubShape(lab, sh)
            if not sub.IsNull(): name(sub, f"{g}_{i:05d}"); ct.SetColor(sub, qc(c), XCAFDoc_ColorSurf)
        cl = st.AddComponent(root, lab, TopLoc_Location()); name(cl, gname)
        log(gname, len(placed), "solids")

    st.UpdateAssemblies()
    w = STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True)   # 먼저 만든다 (생성 시 정적 설정이 초기화됨)
    Interface_Static.SetCVal_s("write.step.schema", "AP214IS")
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    Interface_Static.SetCVal_s("write.step.product.name", "PV_RECYCLING_LINE_REV_G")
    Interface_Static.SetIVal_s("write.surfacecurve.mode", 0)     # 곡면 위 보조 곡선(PCURVE) 생략 → 370 → 148 MB
    log("STEP 변환 중 … CAD 바디", nbody)
    w.Transfer(doc, STEPControl_AsIs)
    if w.Write(a.out) != IFSelect_RetDone: sys.exit("STEP 쓰기 실패")
    log("완료", a.out, pathlib.Path(a.out).stat().st_size // (1024 * 1024), "MB")


if __name__ == "__main__":
    main()
