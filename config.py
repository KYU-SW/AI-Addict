"""
AI-Addict 마취 안전감시 플랫폼 설정.

임계값 근거는 docs/DECISIONS.md D-09에 기록되어 있다:
- MAP 65/55 (주의/위험)
- BIS 40~60 (목표 범위)
- SpO₂ 90/85 (주의/위험)
근거 문헌이 없는 값은 주석에 "팀 설정"으로 표시한다.
"""

# ── VitalDB 케이스 ──────────────────────────────────────────
# 가상 시나리오(data/replayer.py)용 자리표시 ID. 실제 시연 케이스는 data/selected_cases.csv(SELECTED_CASES_CSV)에서 정한다.
# - 실제 케이스 재생기(data/real_replayer.py)는 이 값을 쓰지 않는다.
# - USE_VITALDB_REMOTE = True일 때만 가상 시나리오 재생기가 이 ID로 VitalDB 원격 다운로드를 시도한다.
VITALDB_CASE_IDS: list[int] = [2, 19, 36, 81]
USE_VITALDB_REMOTE: bool = False    # True 설정 시 외부 VitalDB API 다운로드 시도 (data/replayer.py에서 참조, 오프라인 시연 시 False 권장)

# ── 실제 케이스 재생 (1번 주자 재생기 연동) ─────────────────
USE_REAL_CASES: bool = True                    # False면 data/replayer.py 가상 시나리오 사용
SELECTED_CASES_CSV: str = "data/selected_cases.csv"
CASES_DIR: str = "cases"                       # 6_download_cases.py로 받은 폴더
DEMO_CLIPS_DIR: str = "demo"                   # 7_make_demo_clips.py로 자른 시연 구간 (저장소에 포함, 배포 서버용)
REPLAY_FROM_DEMO_START: bool = True            # True: 이벤트 몇 분 전부터 / False: 수술 처음부터 전체

# ── 재생 설정 ────────────────────────────────────────────────
TICK_INTERVAL: float = 1.0          # 초 단위 갱신 주기
DEFAULT_SPEED: int = 1              # 기본 재생 배속
DEMO_DURATION: int = 960            # 시연 길이 (초), 16분

# ── MAP (평균동맥압, mmHg) ────────────────────────────────────
MAP_WARNING_LOW: float = 65.0
MAP_CRITICAL_LOW: float = 55.0
MAP_WARNING_HIGH: float = 110.0
MAP_CRITICAL_HIGH: float = 130.0
MAP_OUTLIER_LOW: float = 20.0       # 생리학적 불가능 하한 (동맥관 플러싱/영점조절 잡음)
MAP_OUTLIER_HIGH: float = 200.0     # 생리학적 불가능 상한 (동맥관 플러싱 잡음, D-09)
MAP_HYPERTENSION_RATIO: float = 1.20  # 환자 기저치 대비 +20% 상승 시 고혈압 기준
MAP_HIGH_RED_DELAY_SEC: int = 60    # MAP 상승 빨강은 이 시간 이상 지속될 때만 (동맥관 플러싱 20~50초 오경보 방지)

# ── Heart Rate (회/분) ────────────────────────────────────────
HR_WARNING_LOW: float = 50.0
HR_CRITICAL_LOW: float = 40.0
HR_WARNING_HIGH: float = 100.0
HR_CRITICAL_HIGH: float = 120.0

# ── SpO₂ (%) ──────────────────────────────────────────────────
SPO2_WARNING: float = 90.0
SPO2_CRITICAL: float = 85.0

# ── BIS & EEG 신호 품질 ───────────────────────────────────────
BIS_TARGET_LOW: float = 40.0
BIS_TARGET_HIGH: float = 60.0
BIS_DEEP_WARNING: float = 30.0
SQI_THRESHOLD: float = 50.0              # 신호품질지수(SQI) 50% 미만 시 센서 불량 판정
SR_SUPPRESSION_THRESHOLD: float = 40.0   # 돌발억제비율(SR) 40% 이상 시 실제 뇌파 억제 의심
EEG_DELTA_ACTIVITY_MIN: float = 30.0     # δ파 비율(%) 30% 이상이면 뇌파 활동 존재로 판정
EEG_BETA_SURGE_DELTA: float = 10.0       # 기저치 대비 β파 비율 +10%p 이상 상승 시 각성파 동반 판정

# ── EtCO₂ (mmHg) ──────────────────────────────────────────────
ETCO2_WARNING_LOW: float = 30.0
ETCO2_WARNING_HIGH: float = 45.0
ETCO2_CRITICAL_HIGH: float = 50.0

# ── 체온 (°C) ──────────────────────────────────────────────────
BT_WARNING_LOW: float = 36.0   # NICE CG65: 심부체온 36.0°C 미만 = 수술 중 저체온
BT_WARNING_HIGH: float = 38.0

# ── 경보 타이밍 ────────────────────────────────────────────────
ALERT_PERSISTENCE_SEC: int = 60     # 주의 상태 지속 → 경보 (초, 기본값)

# ── 문헌 기준 지속시간 (docs/DECISIONS.md D-09) ──
# 지표별 '주의(노랑)' 지속시간. 없는 지표는 ALERT_PERSISTENCE_SEC(60초)
#   SpO2: Ehrenfeld JM et al. Can J Anesth 2010 — 저산소증 = SpO2 < 90% 2분 이상
YELLOW_PERSISTENCE_SEC: dict = {"spo2": 120}
# 지표별 '위험(빨강)' 지속시간. 없는 지표는 즉시 빨강
#   SpO2: Ehrenfeld 2010 — 심한 저산소증 = SpO2 ≤ 85% 2분 이상
RED_PERSISTENCE_SEC: dict = {"spo2": 120}
# BIS 목표 범위(40~60) 이탈이 이 시간 이상 이어지면 빨강 (D-09 팀 결정)
BIS_RED_SUSTAIN_SEC: int = 300
# MAP 55 미만 누적 시간이 이 값 이상이면 회복 후에도 남는 빨강 경고 (AlertWatch OR, Tremper 2018)
MAP_CUMULATIVE_RED_SEC: int = 600
NOISE_SPIKE_RATIO: float = 0.3     # 30 % 급변 = 잡음 의심
NOISE_RECOVERY_SEC: int = 5        # 잡음 복귀 판정 시간 (초)
TRANSIENT_SUPPRESS_MIN_SEC: int = 5  # 이 시간 이상 이탈 후 60초 전 회복 시 '일시 이탈 억제' 1건으로 집계 (초)

# ── 메모리 상한 ────────────────────────────────────────────────
# 이벤트 버스 히스토리(core/event_bus.py)에 보관할 최근 이벤트 수. 판정에는 쓰이지 않고 조회용.
# 1틱에 약 6건(방 4개 생체신호 + 우선순위 + 시스템) → 5000건 ≈ 최근 약 14분
EVENT_HISTORY_MAXLEN: int = 5000

# ── 투약 제안 ──────────────────────────────────────────────────
DRUG_UNIT: float = 0.5             # PROPOFOL_STEP·REMIFENTANIL_STEP이 없을 때의 기본 증감 단위 (agents/medication.py getattr 기본값으로 참조)
PROPOFOL_STEP: float = 0.5         # 프로포폴 증감 단위 (0.3~0.5 mcg/mL)
REMIFENTANIL_STEP: float = 0.5     # 레미펜타닐 증감 단위 (0.5 ng/mL)
PROPOFOL_CE_MIN: float = 1.0       # 프로포폴 Ce 하한 (mcg/mL)
PROPOFOL_CE_MAX: float = 6.0       # 프로포폴 Ce 상한
REMIFENTANIL_CE_MIN: float = 2.0   # 레미펜타닐 Ce 하한 (ng/mL, 팀 설정 — DECISIONS에 문헌 출처 없음)
REMIFENTANIL_CE_MAX: float = 8.0   # 레미펜타닐 Ce 상한

# ── 우선순위 가중치 (계층 분리 + 분 단위 상한) ─────────────────
PRIORITY_BASE_RED: float = 100.0         # RED 기본 점수 (YELLOW가 절대 역전 불가)
PRIORITY_BASE_YELLOW: float = 20.0       # YELLOW 기본 점수
PRIORITY_W_DURATION: float = 2.0         # 분(minute)당 지속시간 가중치
PRIORITY_DURATION_MAX_BONUS: float = 15.0  # 지속시간 보너스 상한 (최대 15점)
# 지표별 생명 위급도 가중치 (같은 단계 안에서 순위 결정, 지속시간 보너스도 이 비율로 축소)
# 실제 데이터 검증: OR-1 저체온(35.3°C) 16분 노랑이 OR-3 저혈압·OR-4 BIS 각성 위험보다 1위가 되던 문제 보정
PRIORITY_PARAM_WEIGHTS: dict = {
    "spo2": 8.0,   # 저산소
    "map": 8.0,    # 저/고혈압
    "etco2": 5.0,  # 환기
    "bis": 5.0,    # 마취 깊이(각성 위험)
    "hr": 4.0,     # 서맥/빈맥
    "bt": 1.0,     # 체온 (진행이 느려 즉시 대응 우선순위 낮음)
    "map_cum": 8.0,  # MAP 55 미만 누적 10분 (저혈압 누적 부담)
}
PRIORITY_W_TREND: float = 5.0            # 추세 가중치 (악화 +5, 호전 -5)

# ── VitalDB 트랙 이름 ─────────────────────────────────────────
VITAL_TRACKS: dict[str, str] = {
    "map":   "Solar8000/ART_MBP",
    "hr":    "Solar8000/HR",
    "spo2":  "Solar8000/PLETH_SPO2",
    "bis":   "BIS/BIS",
    "etco2": "Solar8000/ETCO2",
    "bt":    "Solar8000/BT",
    "sbp":   "Solar8000/ART_SBP",
    "dbp":   "Solar8000/ART_DBP",
    "rr":    "Primus/RR_CO2",
    "pip":   "Primus/PEAK_PRESSURE",
    "tv":    "Primus/TV",
    "mac":   "Primus/MAC",
}

WAVEFORM_TRACKS: dict[str, str] = {
    "ecg":    "SNUADC/ECG_II",
    "abp":    "SNUADC/ART",
    "pleth":  "SNUADC/PLETH",
    "co2":    "SNUADC/CO2",
    "airway": "SNUADC/AWP",
    "eeg":    "BIS/EEG1_WAV",
}
