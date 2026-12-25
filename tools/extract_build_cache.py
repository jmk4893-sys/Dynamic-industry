#!/usr/bin/env python3
"""빌드된 뷰어 HTML 에서 변환 캐시(meta.json, geometry.bin.gz)를 다시 뽑는다.

원본 .sc 가 없어도 이 캐시로 `sc_layout_to_3d.py --reuse` 를 돌려 템플릿만 바꾼 HTML 을 다시 만들 수 있다.
사용: python tools/extract_build_cache.py docs/layout/new-line-layout-3d-shuttle2-rfG.html .sc_work
"""
import base64, json, pathlib, sys

src, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else ".sc_work")
html = src.read_text(encoding="utf-8")
i = html.index("const META = "); j = html.index("\n", i)
meta = json.loads(html[i + len("const META = "):j].rstrip().rstrip(";"))
k = html.index('const GEOMETRY_B64 = "'); kk = html.index("\n", k)
blob = base64.b64decode(html[k + len('const GEOMETRY_B64 = "'):kk].rstrip().rstrip(";").rstrip('"'))
work.mkdir(parents=True, exist_ok=True)
(work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
(work / "geometry.bin.gz").write_bytes(blob)
print(f"{work}/meta.json, geometry.bin.gz ({len(blob) // 1024} KB) — 이제 sc_layout_to_3d.py --reuse --work {work}")
