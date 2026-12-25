#!/usr/bin/env python3
"""PV 재활용 라인 장비별 태그 목록 초안 생성기.

출력: docs/smart-factory/tag-list.csv (Excel 용 UTF-8 BOM), tag-list.xlsx, tag-list.md
태그 이름 규칙: <장비코드>_<부위>_<신호>  (예: RF01_PR_L_FORCE)
상태: 반영 = 현재 3D 설계·시뮬레이션에 센서/구동기가 있음, 신규 = 스마트팩토리 보강 항목으로 추가 필요
"""
import csv, os, sys

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "smart-factory")

EQUIP = [
    ("LINE", "라인 공통", "라인 PLC / MES"),
    ("IN01", "투입 적재대 + 피트 승강 (50장)", "라인 PLC"),
    ("RB01", "로봇 1 (투입 → 프레임 제거기)", "로봇 제어기 → 라인 PLC"),
    ("RB02", "로봇 2 (라우터2 → 배출)", "로봇 제어기 → 라인 PLC"),
    ("RF01", "프레임 제거기", "라인 PLC (리모트 I/O) + 서보 앰프"),
    ("SH01", "이송기 A (프레임 제거기 → 라우터1)", "라인 PLC + 서보 앰프"),
    ("SH02", "이송기 B (라우터1 → 라우터2)", "라인 PLC + 서보 앰프"),
    ("WT01", "대기 테이블 1", "라인 PLC"),
    ("WT02", "대기 테이블 2", "라인 PLC"),
    ("RT01", "라우터 1 (백시트 제거)", "CNC 제어기 → 라인 PLC"),
    ("RT02", "라우터 2 (Si·Cu·Ag 분리)", "CNC 제어기 → 라인 PLC"),
    ("DC01", "집진기 1 (라우터 1)", "집진기 제어반 → 라인 PLC"),
    ("DC02", "집진기 2 (라우터 2)", "집진기 제어반 → 라인 PLC"),
    ("AC01", "압축공기 설비 (컴프레서·드라이어·탱크)", "컴프레서 제어기 → 라인 PLC"),
    ("OUT01", "배출 적재대 (유리 50장)", "라인 PLC"),
    ("NG01", "NG 배출대 1·2 (인출식 카트)", "라인 PLC"),
    ("VS01", "비전 검사 — A 프레임 제거기 카메라 4대, B·C 라우터 1·2 겐트리 라인스캔", "비전 PC → 라인 PLC"),
    ("SF01", "안전 시스템", "안전 PLC"),
    ("EM01", "에너지 계측", "전력량계 / 유량계 → SCADA"),
    ("TR01", "추적·물질수지 (MES)", "MES"),
]

# (태그, 설명, 형, 단위, R/W, 주기, 정상 범위 / 값, 알람 조건, 신호원, 상태)
R = []
def add(*rows): R.extend(rows)

EV, F, M, S = "이벤트", "100 ms", "1 s", "10 s"
STATE_ENUM = "0 정지 / 1 대기 / 2 작동 / 3 일시정지 / 4 고장 / 5 정비 (PackML 축약)"

def std(eq, name):
    """장비 공통 태그: 상태, 모드, 알람, 사이클, 카운터"""
    return [
        (f"{eq}_STATE", f"{name} 상태", "INT", "", "R", EV, STATE_ENUM, "4 고장", "PLC", "신규"),
        (f"{eq}_MODE", f"{name} 운전 모드", "INT", "", "R/W", EV, "0 수동 / 1 자동 / 2 정비", "", "PLC", "신규"),
        (f"{eq}_ALARM_CODE", f"{name} 최우선 알람 코드", "INT", "", "R", EV, "0", "≠ 0", "PLC", "신규"),
        (f"{eq}_CYCLE_T", f"{name} 직전 사이클 시간", "REAL", "s", "R", EV, "", "기준값 +20 % 초과", "PLC", "신규"),
        (f"{eq}_COUNT_OK", f"{name} 정상 처리 누계", "DINT", "장", "R", EV, "", "", "PLC", "신규"),
        (f"{eq}_COUNT_NG", f"{name} 불량·재시도 누계", "DINT", "장", "R", EV, "", "", "PLC", "신규"),
    ]

# ── 라인 공통 ──
add(
    ("LINE_STATE", "라인 상태", "INT", "", "R", EV, STATE_ENUM, "4 고장", "라인 PLC", "신규"),
    ("LINE_MODE", "라인 운전 모드", "INT", "", "R/W", EV, "0 수동 / 1 자동 / 2 정비 / 3 드라이런", "", "라인 PLC", "신규"),
    ("LINE_RECIPE_ID", "현재 레시피 (모듈 종류)", "STRING[16]", "", "R/W", EV, "예: 72C-2278x1134-35", "미등록 레시피", "MES", "신규"),
    ("LINE_TAKT_ACT", "실제 배출 간격 (최근 10장 평균)", "REAL", "s", "R", EV, "20.0 (시뮬레이션)", "> 24", "라인 PLC", "신규"),
    ("LINE_TAKT_PLAN", "계획 배출 간격", "REAL", "s", "R/W", EV, "20.0", "", "MES", "신규"),
    ("LINE_BOTTLENECK", "현재 병목 장비 코드", "STRING[8]", "", "R", S, "RT01 (시뮬레이션)", "", "SCADA 계산", "신규"),
    ("LINE_OEE", "OEE", "REAL", "%", "R", "1 min", "", "< 65", "SCADA 계산", "신규"),
    ("LINE_OEE_A", "가동률 (Availability)", "REAL", "%", "R", "1 min", "", "", "SCADA 계산", "신규"),
    ("LINE_OEE_P", "성능 (Performance)", "REAL", "%", "R", "1 min", "", "", "SCADA 계산", "신규"),
    ("LINE_OEE_Q", "품질 (유리 A 등급 비율)", "REAL", "%", "R", "1 min", "", "", "SCADA 계산", "신규"),
    ("LINE_WIP", "라인 안 재공 (모듈·적층판·유리)", "INT", "장", "R", M, "", "", "라인 PLC", "신규"),
    ("LINE_HEARTBEAT", "PLC ↔ SCADA 통신 확인 카운터", "INT", "", "R", M, "1 s 마다 +1", "5 s 정지", "라인 PLC", "신규"),
)

# ── 투입 적재대 ──
add(*std("IN01", "투입 적재대"))
add(
    ("IN01_PALLET_PRES", "투입 팔레트 있음", "BOOL", "", "R", EV, "", "", "근접 센서", "신규"),
    ("IN01_PALLET_ID", "투입 팔레트 ID", "STRING[20]", "", "R", EV, "", "읽기 실패", "RFID / 바코드", "신규"),
    ("IN01_REMAIN", "남은 모듈 수", "INT", "장", "R", EV, "0~50", "0 (보충 요청)", "PLC 계산", "반영"),
    ("IN01_LIFT_POS", "피트 승강 위치 (맨 윗장 높이)", "REAL", "mm", "R", F, "픽업 높이 ±2", "±5 초과", "서보 엔코더", "반영"),
    ("IN01_LIFT_TRQ", "피트 승강 토크", "REAL", "%", "R", F, "", "> 90", "서보 앰프", "신규"),
    ("IN01_TOP_DETECT", "맨 윗장 감지", "BOOL", "", "R", EV, "", "", "광전 센서", "신규"),
    ("IN01_MOD_ID", "현재 모듈 ID (라벨 판독)", "STRING[32]", "", "R", EV, "", "판독 실패", "바코드·QR 리더", "신규"),
    ("IN01_MOD_WEIGHT", "투입 모듈 무게", "REAL", "kg", "R", EV, "18~30", "레시피 ±10 %", "로드셀 (승강 테이블)", "신규"),
    ("IN01_MOD_SIZE_OK", "모듈 크기 레시피 일치", "BOOL", "", "R", EV, "TRUE", "FALSE", "레이저 거리 센서", "신규"),
    ("IN01_UPSTREAM_OK", "물류 데이터 수신 확인 (정션박스 제거 기록 + 유리·EVA·백시트 두께)", "BOOL", "", "R", EV, "TRUE", "FALSE (NG 배출대 1)", "MES (모듈 ID 조회)", "신규"),
)

# ── 로봇 ──
for eq, nm in [("RB01", "로봇 1"), ("RB02", "로봇 2")]:
    add(*std(eq, nm))
    add(
        (f"{eq}_PRG_NO", f"{nm} 실행 프로그램 번호", "INT", "", "R", EV, "", "", "로봇 제어기", "신규"),
        (f"{eq}_RAIL_POS", f"{nm} 주행 레일 위치", "REAL", "mm", "R", F, "−2,700~+2,700", "", "주행축 엔코더", "반영"),
        (f"{eq}_TCP_X", f"{nm} TCP X", "REAL", "mm", "R", F, "", "", "로봇 제어기", "반영"),
        (f"{eq}_TCP_Y", f"{nm} TCP Y", "REAL", "mm", "R", F, "", "", "로봇 제어기", "반영"),
        (f"{eq}_TCP_Z", f"{nm} TCP Z", "REAL", "mm", "R", F, "", "", "로봇 제어기", "반영"),
        (f"{eq}_VAC_P1", f"{nm} 진공 회로 1 압력", "REAL", "kPa", "R", F, "< −60 (흡착)", "> −50 흡착 중", "진공 센서", "반영"),
        (f"{eq}_VAC_P2", f"{nm} 진공 회로 2 압력", "REAL", "kPa", "R", F, "< −60 (흡착)", "> −50 흡착 중", "진공 센서", "반영"),
        (f"{eq}_CUP_STROKE_OK", f"{nm} 벨로스 컵 압축량 확인 (놓기 전)", "BOOL", "", "R", EV, "TRUE", "FALSE", "컵 스트로크 센서", "반영"),
        (f"{eq}_PAYLOAD", f"{nm} 추정 가반 하중", "REAL", "kg", "R", M, "18~30", "> 60", "로봇 제어기", "신규"),
        (f"{eq}_COLLISION", f"{nm} 충돌 감지", "BOOL", "", "R", EV, "FALSE", "TRUE", "로봇 제어기", "신규"),
        (f"{eq}_J_TEMP_MAX", f"{nm} 관절 모터 최고 온도", "REAL", "°C", "R", S, "< 70", "> 80", "로봇 제어기", "신규"),
        (f"{eq}_UTIL", f"{nm} 가동률", "REAL", "%", "R", "1 min", "", "", "PLC 계산", "반영"),
    )

# ── 프레임 제거기 ──
add(*std("RF01", "프레임 제거기"))
for sd, sn in [("L", "좌"), ("R", "우")]:
    add(
        (f"RF01_UNIT_{sd}_POS", f"{sn} 유닛 주행 위치 (작업 0 기준)", "REAL", "mm", "R", F, "0 / 445 / 845", "목표 ±1 초과", "서보 엔코더 (랙·피니언)", "반영"),
        (f"RF01_UNIT_{sd}_TRQ", f"{sn} 유닛 주행 토크", "REAL", "%", "R", F, "", "> 90", "서보 앰프", "신규"),
        (f"RF01_PR_{sd}_UP", f"{sn} 누름 상승 끝", "BOOL", "", "R", EV, "", "", "리드 스위치", "반영"),
        (f"RF01_PR_{sd}_DN", f"{sn} 누름 하강 끝", "BOOL", "", "R", EV, "", "", "리드 스위치", "반영"),
        (f"RF01_PR_{sd}_FORCE", f"{sn} 누름력", "REAL", "N", "R", F, "500~700 (설정 600)", "범위 밖이면 단변 인발 금지", "로드셀 200 kgf", "반영"),
        (f"RF01_PR_{sd}_P_SET", f"{sn} 누름 압력 설정", "REAL", "MPa", "R/W", EV, "0.12", "", "전공 레귤레이터", "반영"),
        (f"RF01_PR_{sd}_P_ACT", f"{sn} 누름 압력 실제", "REAL", "MPa", "R", M, "설정 ±0.01", "±0.02 초과", "전공 레귤레이터", "반영"),
        (f"RF01_CL_{sd}_LIFT_POS", f"{sn} 클램프 승강 위치", "REAL", "mm", "R", F, "+100 / 0 / −3", "목표 ±0.5 초과", "서보 엔코더 (전동 실린더)", "반영"),
        (f"RF01_CL_{sd}_LIFT_TRQ", f"{sn} 클램프 승강 토크", "REAL", "%", "R", F, "", "> 80", "서보 앰프", "신규"),
        (f"RF01_CL_{sd}_LIFT_HOME", f"{sn} 클램프 승강 원점", "BOOL", "", "R", EV, "", "", "원점 센서", "반영"),
        (f"RF01_CL_{sd}_LIFT_OT", f"{sn} 클램프 승강 과주행 (상·하 OR)", "BOOL", "", "R", EV, "FALSE", "TRUE", "리밋 센서", "반영"),
        (f"RF01_CL_{sd}_PULL_POS", f"{sn} 단변 인발 위치", "REAL", "mm", "R", F, "0 / 100", "인발 끝 < 99.5", "서보 엔코더 (볼스크루 Ø25)", "반영"),
        (f"RF01_CL_{sd}_PULL_FORCE", f"{sn} 단변 인발력", "REAL", "N", "R", F, "실측 후 설정", "설정값 초과 시 정지", "로드셀 (인발 브리지)", "반영"),
        (f"RF01_CL_{sd}_PULL_FMAX", f"{sn} 직전 사이클 최대 인발력", "REAL", "N", "R", EV, "", "추세 상승", "PLC 계산", "신규"),
    )
    for j in (1, 2, 3):
        add(
            (f"RF01_CL_{sd}_JAW{j}_OPEN", f"{sn} 클램프 조 {j} 상부 후크 조 열림", "BOOL", "", "R", EV, "", "", "리드 스위치", "반영"),
            (f"RF01_CL_{sd}_JAW{j}_CLOSE", f"{sn} 클램프 조 {j} 상부 후크 조 닫힘", "BOOL", "", "R", EV, "", "인발 중 FALSE", "리드 스위치", "반영"),
            (f"RF01_CL_{sd}_JAW{j}_FRAME", f"{sn} 클램프 조 {j} 프레임 감지", "BOOL", "", "R", EV, "", "", "근접 센서 M12", "반영"),
            (f"RF01_CL_{sd}_JAW{j}_SWING_DN", f"{sn} 클램프 조 {j} 하부 조 스윙 아래", "BOOL", "", "R", EV, "", "", "로터리 액추에이터 센서", "반영"),
            (f"RF01_CL_{sd}_JAW{j}_SWING_UP", f"{sn} 클램프 조 {j} 하부 조 스윙 수평", "BOOL", "", "R", EV, "", "진입 중 FALSE", "로터리 액추에이터 센서", "반영"),
        )
for sd, sn in [("F", "앞"), ("B", "뒤")]:
    add(
        (f"RF01_LR_{sd}_POS", f"{sn} 장변 캐리지 이동량 (끝 → 중앙)", "REAL", "mm", "R", F, "0 / 1,100", "목표 ±1 초과", "서보 엔코더 (좌우 역나사)", "반영"),
        (f"RF01_LR_{sd}_TRQ", f"{sn} 장변 캐리지 토크 (분리 저항)", "REAL", "%", "R", F, "", "> 80", "서보 앰프", "신규"),
        (f"RF01_LR_{sd}_HOOK_IN", f"{sn} 장변 갈고리 안쪽·홈 높이", "BOOL", "", "R", EV, "", "", "센서", "반영"),
        (f"RF01_LR_{sd}_HOOK_OUT", f"{sn} 장변 갈고리 바깥·위", "BOOL", "", "R", EV, "", "", "센서", "반영"),
        (f"RF01_LR_{sd}_ROLL_INS", f"{sn} 우레탄 롤러 홈 삽입 끝", "BOOL", "", "R", EV, "", "", "실린더 센서", "반영"),
        (f"RF01_LR_{sd}_PULL", f"{sn} 장변 인발량", "REAL", "mm", "R", F, "12 → 25", "확인 시 < 24.5", "변위 센서", "신규"),
    )
add(
    ("RF01_SEQ_STEP", "프레임 제거 단계 번호", "INT", "", "R", EV, "1 진입 … 7 후퇴", "", "PLC", "반영"),
    ("RF01_SHORT_DONE", "단변 2개 인발·낙하 완료 (장변 시작 허가)", "BOOL", "", "R", EV, "", "", "PLC 인터록", "반영"),
    ("RF01_LONG_DONE", "장변 2개 인발·낙하 완료", "BOOL", "", "R", EV, "", "", "PLC 인터록", "반영"),
    ("RF01_SEQ_FAIL", "인발 미완료로 낙하 보류", "BOOL", "", "R", EV, "FALSE", "TRUE", "PLC", "반영"),
    ("RF01_TRAY_LEVEL", "프레임 회수 트레이 적재율", "REAL", "%", "R", S, "< 80", "> 90 (교체 요청)", "초음파 레벨 센서", "신규"),
    ("RF01_TRAY_WEIGHT", "프레임 회수 트레이 무게", "REAL", "kg", "R", S, "", "", "로드셀", "신규"),
    ("RF01_TRAY_IN", "회수 트레이 삽입 확인", "BOOL", "", "R", EV, "TRUE", "FALSE (운전 금지)", "근접 센서", "신규"),
    ("RF01_GUARD_CLOSED", "전면 가드 닫힘", "BOOL", "", "R", EV, "TRUE", "FALSE", "안전 도어 스위치", "반영"),
)

# ── 이송기 ──
for eq, nm in [("SH01", "이송기 A"), ("SH02", "이송기 B")]:
    add(*std(eq, nm))
    add(
        (f"{eq}_X_POS", f"{nm} 주행 위치", "REAL", "mm", "R", F, "", "", "서보 엔코더", "반영"),
        (f"{eq}_X_VEL", f"{nm} 주행 속도", "REAL", "mm/s", "R", F, "≤ 2,400", "", "서보 앰프", "반영"),
        (f"{eq}_X_TRQ", f"{nm} 주행 토크", "REAL", "%", "R", F, "", "> 90", "서보 앰프", "신규"),
        (f"{eq}_Z_POS", f"{nm} 승강 위치 (패드면)", "REAL", "mm", "R", F, "2,150 / 2,800 (이송)", "", "서보 엔코더", "반영"),
        (f"{eq}_Z_VEL", f"{nm} 승강 속도", "REAL", "mm/s", "R", F, "≤ 1,200", "", "서보 앰프", "반영"),
        (f"{eq}_Z_TRQ", f"{nm} 승강 토크", "REAL", "%", "R", F, "", "> 90", "서보 앰프", "신규"),
        (f"{eq}_VAC_P", f"{nm} 흡착 진공", "REAL", "kPa", "R", F, "< −60", "> −50 이송 중", "진공 센서", "반영"),
        (f"{eq}_LOADED", f"{nm} 적층판 들고 있음", "BOOL", "", "R", EV, "", "", "PLC", "반영"),
        (f"{eq}_GAP_MIN", f"{nm} 상대 장비와 최소 간격", "REAL", "mm", "R", F, "≥ 1,300", "< 기준 (정지)", "PLC 계산 (간섭 가드)", "반영"),
        (f"{eq}_UTIL", f"{nm} 가동률", "REAL", "%", "R", "1 min", "", "", "PLC 계산", "반영"),
    )

# ── 대기 테이블 ──
for eq, nm in [("WT01", "대기 테이블 1"), ("WT02", "대기 테이블 2")]:
    add(
        (f"{eq}_STATE", f"{nm} 상태", "INT", "", "R", EV, STATE_ENUM, "4 고장", "PLC", "신규"),
        (f"{eq}_OCCUPIED", f"{nm} 적층판 있음", "BOOL", "", "R", EV, "", "", "광전 센서", "반영"),
        (f"{eq}_VAC_P", f"{nm} 고정 진공", "REAL", "kPa", "R", M, "< −40", "> −30 적재 중", "진공 센서", "신규"),
        (f"{eq}_MOD_ID", f"{nm} 위 모듈 ID", "STRING[32]", "", "R", EV, "", "", "PLC 추적", "신규"),
    )

# ── 라우터 ──
for eq, nm in [("RT01", "라우터 1"), ("RT02", "라우터 2")]:
    add(*std(eq, nm))
    add(
        (f"{eq}_GANTRY_X", f"{nm} 겐트리 X 위치", "REAL", "mm", "R", F, "−1,690 (대기) ~ 2,400", "", "CNC", "반영"),
        (f"{eq}_FEED_ACT", f"{nm} 이송 속도 실제", "REAL", "mm/min", "R", F, "레시피", "", "CNC", "반영"),
        (f"{eq}_PRG_NO", f"{nm} 가공 프로그램 번호", "INT", "", "R", EV, "레시피", "", "CNC", "신규"),
        (f"{eq}_Z_REF", f"{nm} 절삭 기준면 (진공 베드 + 유리 두께)", "REAL", "mm", "R/W", EV, "물류 측정값", "", "MES → CNC", "신규"),
        (f"{eq}_Z_DEPTH_SET", f"{nm} 절삭 깊이 설정 (모듈별)", "REAL", "mm", "R/W", EV, "물류 측정 두께로 계산", "데이터 없음", "MES → CNC", "신규"),
        (f"{eq}_VAC_BED_P", f"{nm} 진공 베드 압력", "REAL", "kPa", "R", F, "< −60", "> −50 가공 중", "진공 센서", "반영"),
        (f"{eq}_COOL_AIR_P", f"{nm} 헤드 냉각 공기 압력", "REAL", "MPa", "R", M, "0.4~0.6", "< 0.3", "압력 스위치", "반영"),
        (f"{eq}_COOL_AIR_FLOW", f"{nm} 헤드 냉각 공기 유량", "REAL", "NL/min", "R", M, "", "기준 −30 %", "유량계", "신규"),
        (f"{eq}_DOOR_CLOSED", f"{nm} 안전 도어 닫힘", "BOOL", "", "R", EV, "TRUE", "FALSE", "안전 도어 스위치", "신규"),
    )
    for h in range(1, 9):
        add(
            (f"{eq}_H{h}_Z", f"{nm} 헤드 {h} Z 위치", "REAL", "mm", "R", F, "", "", "CNC", "반영"),
            (f"{eq}_H{h}_SPD", f"{nm} 헤드 {h} 스핀들 회전수", "REAL", "rpm", "R", M, "레시피", "설정 ±5 %", "스핀들 인버터", "신규"),
            (f"{eq}_H{h}_LOAD", f"{nm} 헤드 {h} 스핀들 부하", "REAL", "%", "R", F, "", "> 85 (공구 마모·과부하)", "스핀들 인버터", "신규"),
            (f"{eq}_H{h}_TEMP", f"{nm} 헤드 {h} 스핀들 온도", "REAL", "°C", "R", S, "< 60", "> 70", "온도 센서", "신규"),
            (f"{eq}_H{h}_VIB", f"{nm} 헤드 {h} 진동 (RMS)", "REAL", "mm/s", "R", M, "< 2.8", "> 4.5", "진동 센서", "신규"),
            (f"{eq}_H{h}_TOOL_LIFE", f"{nm} 헤드 {h} 공구 사용 시간", "REAL", "h", "R", "1 min", "", "수명 90 % 도달", "CNC 카운터", "신규"),
        )

# ── 집진기 ──
for eq, nm, mat in [("DC01", "집진기 1", "백시트 칩"), ("DC02", "집진기 2", "Si·Cu·Ag 칩")]:
    add(
        (f"{eq}_STATE", f"{nm} 상태", "INT", "", "R", EV, STATE_ENUM, "4 고장", "제어반", "신규"),
        (f"{eq}_FAN_RUN", f"{nm} 팬 운전", "BOOL", "", "R", EV, "", "라우터 가공 중 FALSE", "제어반", "반영"),
        (f"{eq}_FAN_HZ", f"{nm} 팬 인버터 주파수", "REAL", "Hz", "R/W", M, "가공 60 / 대기 30", "", "인버터", "신규"),
        (f"{eq}_FAN_A", f"{nm} 팬 전류", "REAL", "A", "R", M, "", "정격 110 % 초과", "인버터", "신규"),
        (f"{eq}_DUCT_P", f"{nm} 덕트 정압", "REAL", "Pa", "R", M, "", "기준 −30 % (흡입 저하)", "차압계", "신규"),
        (f"{eq}_FILTER_DP", f"{nm} 필터 차압", "REAL", "Pa", "R", M, "< 1,500", "> 2,000 (교체 예고)", "차압계", "신규"),
        (f"{eq}_PULSE_CNT", f"{nm} 펄스 탈진 누계", "DINT", "회", "R", EV, "", "", "제어반", "신규"),
        (f"{eq}_RV_RUN", f"{nm} 사이클론 로터리 밸브 운전", "BOOL", "", "R", EV, "", "", "제어반", "반영"),
        (f"{eq}_DRUM_LEVEL", f"{nm} 회수 드럼 레벨 ({mat})", "REAL", "%", "R", S, "< 80", "> 90 (교체 요청)", "레벨 센서", "반영"),
        (f"{eq}_DRUM_WEIGHT", f"{nm} 회수 드럼 무게 ({mat})", "REAL", "kg", "R", S, "", "", "로드셀", "신규"),
        (f"{eq}_SPARK", f"{nm} 스파크 감지", "BOOL", "", "R", EV, "FALSE", "TRUE (차단·경보)", "스파크 디텍터", "신규"),
    )

# ── 압축공기 설비 ──
add(
    ("AC01_STATE", "압축공기 설비 상태", "INT", "", "R", EV, STATE_ENUM, "4 고장", "컴프레서 제어기", "신규"),
    ("AC01_COMP_RUN", "컴프레서 운전", "BOOL", "", "R", EV, "", "", "컴프레서 제어기", "반영"),
    ("AC01_COMP_LOAD", "컴프레서 부하율", "REAL", "%", "R", M, "", "> 90 지속", "컴프레서 제어기", "신규"),
    ("AC01_HDR_P", "주배관 압력", "REAL", "MPa", "R", M, "0.55~0.65", "< 0.5 (라인 정지)", "압력 센서", "반영"),
    ("AC01_TANK_P", "탱크 압력", "REAL", "MPa", "R", M, "", "", "압력 센서", "반영"),
    ("AC01_FLOW", "공급 유량", "REAL", "Nm³/min", "R", M, "", "비가동 중 > 기준 (누기)", "유량계", "신규"),
    ("AC01_DEWPOINT", "드라이어 출구 노점", "REAL", "°C", "R", S, "< 3", "> 7", "노점계", "신규"),
    ("AC01_OIL_TEMP", "컴프레서 토출 온도", "REAL", "°C", "R", S, "< 95", "> 105", "컴프레서 제어기", "신규"),
    ("AC01_RUN_H", "컴프레서 누적 운전 시간", "REAL", "h", "R", "1 min", "", "정비 주기 도달", "컴프레서 제어기", "신규"),
)

# ── 배출 적재대 ──
add(*std("OUT01", "배출 적재대"))
add(
    ("OUT01_PALLET_PRES", "배출 팔레트 있음", "BOOL", "", "R", EV, "", "", "근접 센서", "신규"),
    ("OUT01_PALLET_ID", "배출 팔레트 ID", "STRING[20]", "", "R", EV, "", "", "RFID / 바코드", "신규"),
    ("OUT01_GLASS_CNT", "적재 유리 수", "INT", "장", "R", EV, "0~50", "50 (교체 요청)", "PLC 계산", "반영"),
    ("OUT01_GLASS_WEIGHT", "직전 유리 무게", "REAL", "kg", "R", EV, "", "레시피 ±10 %", "로드셀", "신규"),
    ("OUT01_STACK_H", "적재 높이", "REAL", "mm", "R", EV, "", "", "레이저 거리 센서", "신규"),
)

# ── NG 배출대 ──
for k, nm in [("1", "NG 배출대 1 (로봇1, 투입 검사 NG)"), ("2", "NG 배출대 2 (로봇2, 비전 B·C NG)")]:
    add(
        (f"NG01_{k}_CART_IN", f"{nm} 카트 삽입·고정 확인", "BOOL", "", "R", EV, "TRUE", "FALSE (해당 NG 경로 정지)", "근접 센서 + 위치 핀", "신규"),
        (f"NG01_{k}_COUNT", f"{nm} 적재 수", "INT", "장", "R", EV, "0~10", "10 (교체 요청)", "PLC 계산", "반영"),
        (f"NG01_{k}_STACK_H", f"{nm} 적재 높이", "REAL", "mm", "R", EV, "0~450", "> 430", "레이저 거리 센서", "신규"),
        (f"NG01_{k}_DOOR_CLOSED", f"{nm} 인출 도어 닫힘", "BOOL", "", "R", EV, "TRUE", "FALSE (로봇 해당 구역 진입 금지)", "안전 도어 스위치", "반영"),
        (f"NG01_{k}_LAST_ID", f"{nm} 마지막 적재 모듈 ID", "STRING[32]", "", "R", EV, "", "", "MES", "신규"),
        (f"NG01_{k}_LAST_CODE", f"{nm} 마지막 NG 코드", "INT", "", "R", EV, "1 투입 검사 / 2 비전 B / 3 비전 C", "", "PLC", "반영"),
    )
add(("RF01_NG_MANUAL", "프레임 제거 NG — 수동 제거 요청 (프레임 걸림)", "BOOL", "", "R", EV, "FALSE", "TRUE (경보·정지)", "PLC", "신규"))

# ── 비전 검사 ──
for st, nm in [("A", "프레임 제거기 카메라 4대 (실리콘·프레임 잔류, 모서리 파손)"), ("B", "라우터1 겐트리 라인스캔 (백시트 잔류)"), ("C", "라우터2 겐트리 라인스캔 (유리 균열·EVA 잔류·등급)")]:
    add(
        (f"VS01_{st}_RESULT", f"비전 {st} 판정 — {nm}", "INT", "", "R", EV, "0 OK / 1 재작업 / 2 NG", "2 NG", "비전 PC", "신규"),
        (f"VS01_{st}_DEFECT", f"비전 {st} 결함 코드", "INT", "", "R", EV, "0", "≠ 0", "비전 PC", "신규"),
        (f"VS01_{st}_IMG_ID", f"비전 {st} 이미지 ID (모듈 ID 연결)", "STRING[40]", "", "R", EV, "", "", "비전 PC", "신규"),
    )
add(("VS01_C_GRADE", "배출 유리 등급", "INT", "", "R", EV, "1 A / 2 B / 3 C (파쇄)", "", "비전 PC", "신규"))
add(
    ("VS01_A_TRIG", "비전 A 촬영 트리거 (해제 단계)", "BOOL", "", "W", EV, "", "", "PLC → 비전 PC", "신규"),
    ("VS01_A_RETRY", "비전 A NG 재인발 횟수", "INT", "회", "R", EV, "0~1", "1 회 후 NG (수동 제거)", "PLC", "신규"),
    ("VS01_B_ENC", "비전 B 라인 트리거 (라우터1 겐트리 X 엔코더 분주)", "DINT", "펄스", "R", F, "", "", "CNC 엔코더", "신규"),
    ("VS01_C_ENC", "비전 C 라인 트리거 (라우터2 겐트리 X 엔코더 분주)", "DINT", "펄스", "R", F, "", "", "CNC 엔코더", "신규"),
    ("VS01_B_RESID_PCT", "비전 B 백시트 잔류 면적률", "REAL", "%", "R", EV, "< 0.5", "> 2", "비전 PC", "신규"),
    ("VS01_LIGHT_OK", "비전 조명 상태 (비트 = A1~A4, B, C)", "WORD", "", "R", S, "전부 1", "0 비트", "조명 컨트롤러", "신규"),
)

# ── 안전 ──
add(
    ("SF01_SPLC_OK", "안전 PLC 정상", "BOOL", "", "R", EV, "TRUE", "FALSE", "안전 PLC", "신규"),
    ("SF01_ESTOP_ZONE", "비상정지 구역 상태 (비트 = 구역)", "WORD", "", "R", EV, "0", "≠ 0", "안전 PLC", "신규"),
    ("SF01_DOOR_ZONE", "안전 도어 열림 (비트 = 도어)", "WORD", "", "R", EV, "0 (자동 운전 중)", "≠ 0", "안전 도어 스위치", "신규"),
    ("SF01_LC_ZONE", "라이트 커튼·영역 스캐너 침입 (비트 = 구역)", "WORD", "", "R", EV, "0", "≠ 0", "라이트 커튼 / 스캐너", "신규"),
    ("SF01_LOTO_ACTIVE", "정비 잠금(LOTO) 걸린 장비 (비트 = 장비)", "WORD", "", "R", EV, "", "", "안전 PLC", "신규"),
    ("SF01_AIR_DUMP", "압축공기 잔압 배기 상태", "BOOL", "", "R", EV, "", "", "안전 배기 밸브", "신규"),
)

# ── 에너지 ──
for eq, nm in [("RT01", "라우터 1"), ("RT02", "라우터 2"), ("DC01", "집진기 1"), ("DC02", "집진기 2"), ("AC01", "컴프레서"), ("ROB", "로봇 2대"), ("RF01", "프레임 제거기"), ("SH", "이송기 2대"), ("LINE", "라인 합계")]:
    add(
        (f"EM01_{eq}_KW", f"{nm} 순간 전력", "REAL", "kW", "R", M, "", "", "전력량계", "신규"),
        (f"EM01_{eq}_KWH", f"{nm} 누적 전력량", "REAL", "kWh", "R", "1 min", "", "", "전력량계", "신규"),
    )
add(
    ("EM01_KWH_PER_MOD", "모듈 1장당 전력량", "REAL", "kWh/장", "R", "1 min", "", "기준 +15 %", "SCADA 계산", "신규"),
    ("EM01_AIR_PER_MOD", "모듈 1장당 압축공기", "REAL", "Nm³/장", "R", "1 min", "", "기준 +15 %", "SCADA 계산", "신규"),
)

# ── 추적·물질수지 ──
add(
    ("TR01_MOD_ID", "추적 레코드 모듈 ID", "STRING[32]", "", "R", EV, "", "", "MES", "신규"),
    ("TR01_MOD_MAKER", "모듈 제조사·모델 (라벨)", "STRING[40]", "", "R", EV, "", "", "MES", "신규"),
    ("TR01_JBOX_REMOVED", "정션박스·케이블 제거 (물류 기록)", "BOOL", "", "R", EV, "TRUE", "FALSE (투입 금지)", "물류 → MES", "신규"),
    ("TR01_T_GLASS", "유리 두께 (물류 측정)", "REAL", "mm", "R", EV, "2.0~4.0 (보통 3.2)", "범위 밖", "물류 → MES", "신규"),
    ("TR01_T_EVA_F", "앞 EVA 두께 (유리 쪽, 물류 측정)", "REAL", "mm", "R", EV, "0.3~0.6", "범위 밖", "물류 → MES", "신규"),
    ("TR01_T_EVA_B", "뒤 EVA 두께 (백시트 쪽, 물류 측정)", "REAL", "mm", "R", EV, "0.3~0.6", "범위 밖", "물류 → MES", "신규"),
    ("TR01_T_BACKSHEET", "백시트 두께 (물류 측정)", "REAL", "mm", "R", EV, "0.3~0.4", "범위 밖", "물류 → MES", "신규"),
    ("TR01_T_IN", "투입 시각", "DATE_TIME", "", "R", EV, "", "", "MES", "신규"),
    ("TR01_T_OUT", "배출 시각", "DATE_TIME", "", "R", EV, "", "", "MES", "신규"),
    ("TR01_W_IN", "투입 무게", "REAL", "kg", "R", EV, "", "", "IN01_MOD_WEIGHT", "신규"),
    ("TR01_W_GLASS", "회수 유리 무게", "REAL", "kg", "R", EV, "", "", "OUT01_GLASS_WEIGHT", "신규"),
    ("TR01_W_FRAME", "회수 알루미늄 무게 (트레이 증가분)", "REAL", "kg", "R", EV, "", "", "RF01_TRAY_WEIGHT", "신규"),
    ("TR01_W_DC1", "회수 백시트 칩 무게 (드럼 증가분)", "REAL", "kg", "R", EV, "", "", "DC01_DRUM_WEIGHT", "신규"),
    ("TR01_W_DC2", "회수 Si·Cu·Ag 칩 무게 (드럼 증가분)", "REAL", "kg", "R", EV, "", "", "DC02_DRUM_WEIGHT", "신규"),
    ("TR01_MASS_BAL", "물질수지 오차 (투입 − 회수 합)", "REAL", "%", "R", EV, "< 3", "> 5", "MES 계산", "신규"),
    ("TR01_RESULT", "모듈 처리 결과", "INT", "", "R", EV, "0 정상 / 1 재작업 / 2 NG 배출", "", "MES", "신규"),
)

HEAD = ["태그", "장비", "설명", "형", "단위", "R/W", "주기", "정상 범위 / 값", "알람 조건", "신호원", "상태"]


def rows():
    for t in R:
        yield [t[0], t[0].split("_")[0]] + list(t[1:])


def main():
    os.makedirs(OUT, exist_ok=True)
    data = list(rows())
    tags = [r[0] for r in data]
    dup = {t for t in tags if tags.count(t) > 1}
    if dup: sys.exit(f"중복 태그: {sorted(dup)}")
    with open(os.path.join(OUT, "tag-list.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(HEAD); w.writerows(data)
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        wb = Workbook(); ws = wb.active; ws.title = "태그 목록"
        ws.append(HEAD)
        for r in data: ws.append(r)
        hdr = PatternFill("solid", fgColor="2F5A4B")
        for c in ws[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = hdr; c.alignment = Alignment(vertical="center")
        new = PatternFill("solid", fgColor="FFF4D6")
        for row in ws.iter_rows(min_row=2):
            if row[10].value == "신규": row[10].fill = new
        for i, wdt in enumerate([30, 8, 44, 11, 9, 6, 9, 30, 28, 26, 7], 1): ws.column_dimensions[get_column_letter(i)].width = wdt
        ws.freeze_panes = "C2"; ws.auto_filter.ref = ws.dimensions
        ws2 = wb.create_sheet("장비 코드")
        ws2.append(["코드", "장비", "신호 연결", "태그 수", "반영", "신규"])
        for e, n, src in EQUIP:
            sub = [r for r in data if r[1] == e]
            ws2.append([e, n, src, len(sub), sum(r[10] == "반영" for r in sub), sum(r[10] == "신규" for r in sub)])
        for c in ws2[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = hdr
        for i, wdt in enumerate([8, 44, 34, 8, 8, 8], 1): ws2.column_dimensions[get_column_letter(i)].width = wdt
        wb.save(os.path.join(OUT, "tag-list.xlsx"))
    except ImportError:
        print("openpyxl 없음 — xlsx 생략")
    n_ref = sum(r[10] == "반영" for r in data)
    L = ["# 장비별 태그 목록 (초안)", "",
         "PV 재활용 라인의 PLC·SCADA·MES 신호 목록 초안입니다. `tools/gen_tag_list.py` 로 생성하며, 같은 내용이 `tag-list.csv`·`tag-list.xlsx` 에 있습니다.", "",
         f"- 태그 수: **{len(data)}개** (현재 설계에 센서·구동기가 있는 것 {n_ref}개, 새로 추가할 것 {len(data) - n_ref}개)",
         "- 이름 규칙: `<장비코드>_<부위>_<신호>` — 좌우는 `_L`/`_R`, 앞뒤는 `_F`/`_B`, 클램프 조는 `JAW1~3`, 라우터 헤드는 `H1~H8`",
         "- 형: BOOL / INT / DINT / REAL / WORD(비트 묶음) / STRING[n] / DATE_TIME",
         "- 주기: 100 ms (모션·힘), 1 s (공정), 10 s (레벨·온도), 1 min (집계), 이벤트 (상태·ID)",
         "- 상태: **반영** = 현재 3D 설계·시뮬레이션에 있음, **신규** = README \"스마트팩토리 보강 항목\"에 따라 추가할 것",
         "- 정상 범위의 수치 중 인발력·누름력·사이클 기준값은 시뮬레이션 가정값입니다. 시운전 실측으로 바꿔야 합니다.", "",
         "## 장비 코드", "", "| 코드 | 장비 | 신호 연결 | 태그 | 반영 | 신규 |", "|---|---|---|---:|---:|---:|"]
    for e, n, src in EQUIP:
        sub = [r for r in data if r[1] == e]
        L.append(f"| {e} | {n} | {src} | {len(sub)} | {sum(r[10]=='반영' for r in sub)} | {sum(r[10]=='신규' for r in sub)} |")
    for e, n, _ in EQUIP:
        sub = [r for r in data if r[1] == e]
        if not sub: continue
        L += ["", f"## {e} — {n}", "", "| 태그 | 설명 | 형 | 단위 | R/W | 주기 | 정상 범위 / 값 | 알람 조건 | 신호원 | 상태 |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in sub:
            L.append("| " + " | ".join([f"`{r[0]}`"] + [str(x).replace("|", "\\|") for x in r[2:]]) + " |")
    with open(os.path.join(OUT, "tag-list.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"{len(data)} tags, 반영 {n_ref}, 신규 {len(data) - n_ref}")


if __name__ == "__main__":
    main()
