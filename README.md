# 💉 AI-Addict: 다중 수술방 마취 안전감시 플랫폼

[![tests](https://github.com/KYU-SW/AI-Addict/actions/workflows/tests.yml/badge.svg)](https://github.com/KYU-SW/AI-Addict/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](.python-version)
[![시연 사이트](https://img.shields.io/badge/demo-ai--addict--xdso.onrender.com-46E3B7.svg)](https://ai-addict-xdso.onrender.com)

<sub>Multi-Operating-Room Anesthesia Safety Monitoring Platform (Multi-Agent System)</sub>

> ⚠️ 본 프로젝트는 공개 데이터셋 기반의 **연구·교육용 시뮬레이션**입니다. 실제 임상 환경에서 사용할 수 없으며, 의료진의 판단이나 마취 행위를 대신하지 않습니다.

🌐 **시연 사이트:** https://ai-addict-xdso.onrender.com (보기 전용, 무료 서버라 첫 접속 시 30초\~1분 로딩)

---

## 📌 이 프로젝트가 왜 필요한가

### 1. 마취 전문의 한 명이 여러 수술방을 동시에 책임지는 현실
- 국내 마취통증의학과 전문의 5,453명 중 종합병원급 이상에서 일하는 인원은 1,867명(34%)뿐입니다 (보건복지부, 2024.8).
- 2024년 전공의 이탈 이후 수술방 40\~50%가 닫혔고, 가장 큰 이유로 마취과 인력 부족이 꼽혔습니다 (중앙일보 2024.8, 복지부 설명자료 인용).
- 인력이 부족한 병원에서는 전문의 1명이 여러 수술방을 맡는 경우가 보도되고 있습니다 (메디게이트뉴스, 2023). 빈도에 대한 공식 통계는 없습니다.

> 국내 수치의 원문 확인 기록은 [`docs/DECISIONS.md`](docs/DECISIONS.md) D-13에 있습니다.

### 2. 동시에 맡는 방이 늘수록 환자 위험이 커진다
- 미국 23개 병원 수술 자료 분석에서, 마취 전문의가 **3\~4개 수술을 겹쳐 맡으면** 1\~2개를 맡을 때보다 합병증·사망률이 **5.06% → 5.75%로 증가**했습니다 (Burns et al., *JAMA Surgery* 2022).
- 한 사람이 모든 방의 모니터를 동시에 볼 수 없으니, **어느 방부터 봐야 하는지**를 빨리 아는 것이 중요합니다.

### 3. 경보가 너무 많으면 진짜 경보를 놓친다 (경보 피로)
- 수술 중 기준값만으로 울린 경보 4,893건 중 **71.84%가 임상적으로 무관**했고, 대부분 기준을 살짝·잠깐 벗어난 경우였습니다. 지연 시간을 두자 경보가 진짜일 확률(양성예측도)이 **28.16% → 46.15%로** 올랐습니다 (Schmid et al., *J Clin Monit Comput* 2017).
- 가짜 경보가 쌓이면 의료진이 경보에 둔감해지고, 진짜 경보에 늦게 반응하게 됩니다.

### 그래서 AI-Addict는
수술방마다 배치된 감시 에이전트가 **가짜 경보(센서 문제·순간 잡음)를 걸러내고**, 중앙 감독 에이전트가 4개 방을 위험도 순으로 정렬해
**"지금 의사가 먼저 가야 할 방"** 을 알려줍니다.

> 이 시스템은 의사를 줄이기 위한 도구가 아니라, **이미 여러 방을 맡은 의사가 놓치는 순간을 줄이기 위한 도구**입니다.
> 투약 조정은 **제안만** 하며, 모든 의학적 판단과 처치는 전문의가 직접 승인·수행합니다.

실제 수술방 대신 서울대학교병원 공개 데이터셋 **VitalDB**의 실제 수술 기록 4건을 재생해 **가상 수술방 4개**를 구성합니다.

---

## 👥 팀원 및 역할

| 이름 | 역할 | 담당 |
|:----:|:----:|------|
| [김민혁](https://github.com/rlaalsgur187) | PM | 일정·요구사항 관리, 팀 의사결정 조율 |
| [류광민](https://github.com/ssy9884-ux) | QA | 실제 VitalDB 데이터 연동·시연 구간 검증, 재생기 ↔ 에이전트 연결 |
| [이준용](https://github.com/leejunyong06) | CM | 형상 관리(저장소·브랜치·산출물 버전), 단계별 산출물 문서 관리 |
| [이민준](https://github.com/MANBI049) | ENG | 멀티 에이전트·경보 판단 로직 구현, 실시간 대시보드, 서버 배포 |

> PM: Project Manager · QA: Quality Assurance · CM: Configuration Manager · ENG: Engineer / 이름을 누르면 GitHub로 이동합니다.

---

## ✨ 주요 기능

- 🏥 **실제 수술 기록 재생** — VitalDB 수술 4건의 16분 시연 구간을 동시에 재생 (배속·구간 이동)
- 🩺 **방별 실시간 감시** — MAP·HR·SpO₂·BIS·EtCO₂·체온을 문헌 기준으로 판정 (아래 '판단 기준' 참고)
- 🔧 **센서 문제 감별** — BIS=0일 때 신호품질(SQI)과 원시 뇌파(δ·α·β)를 함께 보고 "진짜 뇌파 억제"와 "센서 탈락"을 구분
- 🛡️ **경보 억제 내역** — 걸러낸 사건을 **판단 근거와 함께** 기록
  - 센서 잡음: 센서 불량, 순간 잡음, 동맥관 세척
  - 일시 이탈: 기준선을 잠깐 벗어났다가 회복된 경우
- 📊 **위험도 우선순위** — 경보 단계, 지표 위급도, 지속시간, 추세로 4개 방을 점수화해 "먼저 갈 방" 순으로 정렬
- 💊 **투약 조정 제안** — 프로포폴·레미펜타닐 목표 농도 증감을 **제안만** 하고, 전문의 승인 시에만 반영. 응급(빨강) 진입 시 대기 중 제안 자동 취소
- 📝 **감사 기록** — 모든 경보·제안·승인/반려를 기록하고 통계 보고서 제공
- 🖥️ **2단계 화면** — 중앙 화면(4개 방 한눈에) + 방 클릭 시 상세 화면(뇌파 3대역, 60초 추세)
- 👁 **보기 전용 모드** — 배포 사이트에서 관리자 키가 없는 방문자는 화면만 보고 조작 불가

---

## 🧠 시스템 구조

```mermaid
flowchart TB
    subgraph L1["① 가상 수술방 (VitalDB 재생기)"]
        direction LR
        R1["OR-1"] ~~~ R2["OR-2"] ~~~ R3["OR-3"] ~~~ R4["OR-4"]
    end

    subgraph L2["② 방마다 배치되는 에이전트 (×4)"]
        direction LR
        RM["감시 에이전트<br/>RoomMonitor<br/>경보 판정·잡음/센서 감별"]
        MED["투약 제안 에이전트<br/>Medication<br/>목표 농도 증감 제안"]
    end

    subgraph L3["③ 중앙 에이전트"]
        direction LR
        SUP["감독 에이전트<br/>Supervisor<br/>위험도 점수·우선순위<br/>응급 시 제안 취소"]
        REC["기록 에이전트<br/>Recorder<br/>감사 로그·통계"]
    end

    D["④ 대시보드<br/>(WebSocket 실시간)"]
    M(("담당<br/>전문의"))

    L1 --> RM
    L1 --> MED
    RM -- "경보·센서·억제 내역" --> SUP
    MED -- "투약 제안" --> SUP
    SUP --> REC
    RM --> REC
    SUP --> D
    D --> M
    M -- "승인 / 반려" --> SUP
```

| 에이전트 | 파일 | 하는 일 |
|----------|------|--------|
| 감시 (RoomMonitor) | `agents/room_monitor.py` | 방마다 1개. 지표별 문헌 기준 판정, 지속시간 규칙, 잡음·센서 감별, 억제 내역 기록 |
| 투약 제안 (Medication) | `agents/medication.py` | 방마다 1개. BIS·MAP 추세로 프로포폴·레미펜타닐 목표 농도 조정 **제안** (승인 전에는 아무것도 바뀌지 않음) |
| 감독 (Supervisor) | `agents/supervisor.py` | 4개 방 위험도 점수화·순위, 응급 진입 시 대기 제안 자동 취소, 승인/반려 처리 |
| 기록 (Recorder) | `agents/recorder.py` | 모든 이벤트 감사 기록, 제안 수용률 등 통계 보고서 |

에이전트끼리는 `core/event_bus.py`의 이벤트 버스로 메시지를 주고받습니다.

### 설계 원칙
1. **경보 판정은 문헌 근거의 규칙 기반으로 고정합니다.** 판단 과정이 설명 가능해야 하기 때문입니다.
2. **두 층 구조:** 각 수술방 모니터의 즉시 경보(1층)는 그대로 두고, 이 시스템은 그 위에서 여러 방의 순위를 매기는 **보조 계층(2층)** 입니다.
3. **사람이 최종 결정:** 투약은 제안까지만, 승인·처치는 전문의가 합니다.

---

## ⚖️ 판단 기준

모든 기준값은 `config.py`에 모여 있고, 결정 과정은 [`docs/DECISIONS.md`](docs/DECISIONS.md) D-09에 기록되어 있습니다.

### 1. 지표별 경보 기준

> 아래 지속시간은 **2층(전문의용 우선순위)** 에만 적용됩니다. 수술방 안 모니터의 즉시 경보는 그대로 울립니다.

| 지표 | 🟡 주의 | 🔴 위험 | 근거 |
|------|--------|--------|------|
| **MAP↓** | 65 mmHg 미만 **1분 이상** | 55 미만 **즉시** / 55 미만 **누적 10분** 시 회복 후에도 유지되는 위험 경고 | 주의: POQI 합의문(MAP 65 미만 회피 권고) · 위험: AlertWatch OR 기본값 |
| **MAP↑** | 110 초과 1분 이상 | 130 초과가 **60초 이상** | 팀 설정. 실제 데이터에서 동맥관 세척으로 MAP 140\~237이 수십 초 튀는 것을 확인해 위험 단계에 지연을 둠 |
| **SpO₂** | 90% 미만 **2분 이상** | 85% 이하 **2분 이상** | Ehrenfeld 2010 (마취 95,407건 기준 저산소증·심한 저산소증 정의) |
| **BIS** | 목표 범위 40\~60 이탈 1분 이상 | 이탈 **5분 이상**, 또는 30 미만 즉시 | 40\~60은 일반 마취 유지 목표 범위 · 5분·30은 팀 결정 |
| **HR** | 50 미만 또는 100 초과, 1분 이상 | 40 미만 또는 120 초과 | 주의: 수술 중 서맥 50 미만(OpenAnesthesia), 빈맥 100 초과는 수술 후 심근손상과 연관(VISION) · 위험: 팀 설정 |
| **EtCO₂** | 30 미만 또는 45 초과, 1분 이상 | 50 초과 | 정상 35\~45 mmHg. 마취 중 30\~35는 흔히 유지하는 경도 저탄산이라(Way & Hill 2011) 30 미만부터 경보 · 위험: 팀 설정 |
| **체온** | 36.0°C 미만 또는 38.0°C 초과, 1분 이상 | — | NICE CG65 (심부체온 36.0°C 미만 = 수술 중 저체온) · 38.0은 팀 설정 |

**지속시간을 두는 이유:** 기준값만 쓰면 경보의 71.84%가 임상적으로 무관했고, 지연을 두면 진짜 경보 비율이 크게 올라갑니다 (Schmid 2017).

### 2. 가짜 경보 감별 규칙

| 유형 | 판정 규칙 | 처리 |
|------|----------|------|
| **센서 불량 (BIS)** | SQI 50% 미만, 또는 BIS=0인데 δ파 30% 이상·SR 40% 미만으로 뇌파가 살아 있음 | 의료 위험 경보 대신 **🔧 센서 점검**으로 분류 |
| **측정 아티팩트** | MAP 20 미만 또는 200 초과 (생리적으로 불가능) | 즉시 기각 |
| **순간 잡음** | 직전 10초 중앙값 대비 30% 이상 급변 후 5초 안에 복귀 | 기각. 6초 이상 지속되면 실제 변화로 인정 |
| **동맥관 세척** | MAP 위험 수준 상승이 60초 안에 끝남 | 위험 경보 보류, 센서 잡음으로 기록 |
| **일시 이탈** | 주의 범위를 5초 이상 벗어났다가 지속시간 기준 전에 회복 | 경보 보류, 일시 이탈로 기록 |

BIS 센서 불량 감별은 BIS 수치가 근전도·전기 간섭 등으로 잘못 표시될 수 있다는 보고(Bruhn 2000 등)에 근거해, **수치 하나가 아니라 원시 뇌파를 함께 보도록** 설계했습니다.

### 3. 우선순위 점수

```
점수 = 단계 기본점수 + 지표 위급도 + (지속시간 보너스 × 위급도 비율) + 추세
```

| 항목 | 값 |
|------|----|
| 단계 기본점수 | 🔴 위험 100 > 🟡 주의 20 > 🔧 센서 점검 5 > 🟢 정상 0 (단계가 다르면 절대 역전되지 않음) |
| 지표 위급도 | SpO₂·MAP 8 > EtCO₂·BIS 5 > HR 4 > 체온 1 |
| 지속시간 보너스 | 분당 2점, 최대 15점. 지표 위급도 비율(위급도/8)을 곱함. 덜 급한 지표가 오래 지속돼도 급한 지표의 새 경보를 앞지르지 못하게 하기 위함 |
| 추세 | 악화 +5, 호전 −5 |

실제 데이터 검증에서 "16분째 저체온 노랑인 방"이 "방금 저혈압이 시작된 방"보다 1위가 되는 문제를 발견해 위급도 비율 방식으로 보정했습니다.

### 4. 투약 제안 규칙 (제안만, 승인 필요)
- BIS > 60이 30초 이상 → 프로포폴 +0.5 mcg/mL 제안 / BIS < 40 → −0.5 (센서 불량 시 보류)
- MAP < 65가 30초 이상 → 레미펜타닐 −0.5 ng/mL 감량 고려 제안 (하한 2.0, 수액·승압제 병행은 의사 판단)
- 같은 약물은 제안 후 60초 쿨다운. **응급(빨강) 진입 시 대기 중 제안 자동 취소**

---

## 🔍 기존 연구·시스템과의 차별점

| 기존 연구·시스템 | 내용 | AI-Addict와의 차이 |
|------------------|------|-------------------|
| **AlertWatch OR** (Tremper et al., *BMC Anesthesiol* 2018) | 여러 데이터를 모아 색·문자로 경보하는 FDA 승인 의사결정 지원 화면 | 환자 **한 명**의 화면 중심 → 우리는 **4개 방을 한 화면에서 위험도 순으로 정렬** |
| **Anesthesiology Control Tower** (WashU, TECTONICS 시험 *Br J Anaesth* 2024) | 수술실 밖 의료진이 원격으로 여러 방을 감시. 71,927건 무작위 시험에서 30일 사망·합병증 개선은 확인되지 않음 | **사람이** 전체를 지켜보는 구조 → 우리는 **에이전트가 먼저 거르고 순위를 정리**해 사람의 부담을 줄임 |
| **Acumen HPI** (Edwards) | 동맥압 파형으로 저혈압을 예측하는 상용 소프트웨어 | 단일 환자·특정 장비 필요 → 우리는 다중 방 통합, **공개 데이터로 누구나 재현 가능** |
| **서울아산병원 저혈압 예측 AI** (*IEEE TNNLS* 2023) | 판단 근거를 함께 제시하는 저혈압 예측 모델 | 단일 지표 예측 연구 → 우리는 **여러 지표·여러 방을 묶는 감독 흐름** |
| **적응형 경보 지연** (Schmid et al., *J Clin Monit Comput* 2017) | 기준 이탈 정도에 따라 경보를 지연해 무관한 경보를 줄임 | 단일 환자의 경보 수 감소 → 우리는 지연 규칙에 **센서 감별·우선순위**를 결합하고, **걸러낸 이유를 기록해 보여줌** |

### AI-Addict만의 특징
1. **BIS 센서 탈락 감별:** BIS=0을 그대로 "뇌파 억제 응급"으로 보지 않고, SQI와 원시 뇌파(δ·α·β)를 함께 봐서 센서 문제를 걸러냅니다. 실제 OR-2 사례에서 BIS 0인데 δ파 71.8%가 살아 있음을 확인했습니다.
2. **설명 가능한 억제:** 경보를 왜 안 냈는지(센서 잡음 / 일시 이탈)를 사건마다 근거와 함께 남겨, 의료진이 시스템 판단을 검증할 수 있습니다.
3. **다중 방 우선순위:** 위험 단계가 다르면 절대 역전되지 않는 점수 체계와 지표 위급도 가중치를 씁니다.
4. **사람 중심 안전장치:** 투약은 제안만 하고, 응급 시 대기 중 제안을 자동 취소하며, 뒤늦은 승인도 차단합니다.
5. **실제 데이터 검증:** 실제 VitalDB 수술 기록으로 경보 시각과 1위 변화를 자동 검사합니다(`test_demo_clips.py`).

---

## 🎬 시연 시나리오 (실제 VitalDB 16분 구간)

| 방 | 케이스 성격 | 시연에서 보여줄 것 |
|----|------------|------------------|
| OR-1 | 혈역학 안정, 경도 저체온(35.3°C) | 동맥관 세척으로 MAP가 튀어도 위험 경보 없음. 체온 주의만 있고, 급한 경보(MAP·BIS·HR)가 있는 방보다 앞서지 않음 |
| OR-2 | 안정, BIS 순간 0 | 센서 문제로 판정해 의료 경보 억제. 원시 뇌파는 정상임을 상세 화면에서 확인 |
| OR-3 | 수술 중 저혈압 | MAP 65 미만 1분 → 주의, 55 미만 → 위험·응급, 우선순위 1위 |
| OR-4 | BIS 목표 범위 이탈(각성 위험) | OR-3 회복 후 1위로 교체되는 장면 |

- OR-1은 다른 방에도 체온 주의만 있을 때(약 3:26\~4:46, 5:12\~5:26) 점수가 같아 방 번호 순으로 1위에 표시됩니다. 이때도 급한 경보가 있는 방보다 앞서지는 않습니다.
- 시각은 `python test_demo_clips.py` 실행 결과(2026-11-30 코드 기준)입니다. OR-3 회복 후 OR-4가 1위로 바뀌는 시각은 12:05이고, OR-4는 BIS 목표 범위 이탈이 5분을 넘는 15:56에 빨강이 됩니다.

상단 **시연 구간 바로가기** 버튼으로 각 장면 10초 전으로 이동할 수 있습니다. 상세 타임라인은 `docs/DECISIONS.md` D-07(변경 표) 참고.

---

## 🚀 실행 방법

```bash
pip install -r requirements-server.txt   # 서버 구동용 최소 패키지
python main.py                            # → http://localhost:8000
```

- 저장소의 `demo/`에 실제 VitalDB 시연 구간(4개 방 합계 약 4MB)이 들어 있어 바로 실제 데이터로 동작합니다.
- `demo/`와 `cases/`가 모두 없거나 `config.USE_REAL_CASES = False`이면 가상 시나리오로 자동 대체됩니다.

### 테스트
> 테스트 전체 실행에는 `requirements.txt`가 필요합니다. `requirements-server.txt`만 설치하면 `test_real_replayer.py`가 pandas·pyarrow가 없어 실패합니다.

```bash
pip install -r requirements.txt -r requirements-dev.txt   # 전체 패키지 + pytest·ruff
pytest                        # 전체 테스트 (아래 스크립트 5개 + 단위 테스트, tests/)
pytest --cov                  # agents/·core/ 커버리지 측정
ruff check .                  # 린트
```

기존 검증 스크립트는 하나씩 직접 실행할 수도 있습니다 (`pytest`는 이 5개를 별도 프로세스로 함께 실행합니다).
```bash
python test_integrity.py      # 에이전트 핵심 규칙 무결성
python test_boot.py           # 가상 시나리오 16분 통합 검증
python test_timeline.py       # 시연 타임라인
python test_real_replayer.py  # 실제 데이터 재생기
python test_demo_clips.py     # 실제 VitalDB 16분 구간 → 경보 시각·1위 변화·메모리 검증
```

- GitHub Actions가 push·PR마다 `ruff` → `pytest`(커버리지) → 시연 벤치마크 재현 확인을 실행합니다 ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)).
- 커버리지 실측: **agents/·core/ 90%** (문장+분기, 테스트 71개, 2026-12-01 `pytest --cov` 측정. 파일별 77\~100%).
- 단위 테스트가 확인하는 것: 경보 상태 전이, SpO₂ 2분·BIS 5분·MAP 55 미만 누적 10분 규칙, 동맥관 세척 지연, 잡음·센서 감별, 우선순위 단계 비역전, 응급 시 제안 자동 취소·뒤늦은 승인 차단, 보기 전용 모드(403), 정적 파일 경로 조작 차단.

### 정량 평가
```bash
python evaluation/run_demo_benchmark.py   # demo/ 4건 → results/benchmark.md (CI에서 재현 확인)
python evaluation/run_holdout.py          # 시연에 안 쓴 사건 26건 → results/holdout.md (인터넷 필요, CI 제외)
```
- 시연 4건 실측 (16분, 6개 지표, 경보 = 지표별 경보 사건 수): **원시 기준 65회 → 지속시간 규칙만 17회 → 전체 시스템 11회 (83.1% 감소)**.
  OR-2 BIS 센서 문제는 빨강 0회(센서 감별을 끄면 빨강), OR-3 저혈압은 사건 시작 26초 뒤 노랑·110초 뒤 빨강. 자세한 표는 [`results/benchmark.md`](results/benchmark.md).
- 4건은 시연용으로 고른 사례라 일반화 근거가 아닙니다. 홀드아웃 결과는 `results/holdout.md`에 실측 그대로 기록합니다.

### 배포 (Render)
- `render.yaml` 블루프린트로 배포합니다. `main`에 push하면 자동 재배포됩니다.
- 환경변수 **`ADMIN_KEY`** 를 설정하면 방문자는 보기 전용이 됩니다. 발표자는 `사이트주소/?key=비밀키`로 한 번 접속하면 조작할 수 있고, 키는 주소창에서 자동으로 지워집니다.
- 서버 메모리는 약 110MB로, 무료 플랜(512MB)에서 동작합니다.

### 데이터 다시 만들기 (선택)
수술 전체 기록(케이스당 약 130\~195MB)은 저장소에 없고 팀 드라이브에 공유합니다.
```bash
pip install -r requirements.txt
python data/scripts/6_download_cases.py      # cases/ 에 수술 전체 다운로드
python data/scripts/7_make_demo_clips.py     # demo/ 시연 구간 다시 자르기
```

---

## 🛠 기술 스택

| 구분 | 기술 |
|------|------|
| 백엔드 | Python, FastAPI, WebSocket, Uvicorn |
| 에이전트 | Python 클래스 + 자체 이벤트 버스 (`core/event_bus.py`) |
| 데이터 | VitalDB, NumPy (서버), Pandas·PyArrow·SciPy (데이터 준비 스크립트) |
| 프론트엔드 | HTML, CSS, 바닐라 JavaScript, Chart.js |
| 배포 | Render (블루프린트 `render.yaml`) |

---

## 📁 프로젝트 구조

```
AI-Addict/
├── main.py                 # FastAPI 서버, 1초 단위 시뮬레이션 루프, WebSocket·조작 API
├── config.py               # 모든 판단 기준값·가중치 (문헌 근거 주석 포함)
├── agents/                 # 감시·투약 제안·감독·기록 에이전트
├── core/                   # 이벤트 버스, 데이터 모델, 열거형
├── data/
│   ├── real_replayer.py    # 실제 VitalDB 시연 구간 재생기
│   ├── replayer.py         # 가상 시나리오 (대체용)
│   ├── selected_cases.csv  # 시연 케이스 4건, 방 배정·시작 지점
│   └── scripts/            # 케이스 선정·다운로드·시연 구간 생성 (1~7번)
├── demo/                   # 실제 시연 구간 (.npz, 약 4MB)
├── replay/                 # 원본 재생기·확인 화면
├── static/                 # 대시보드 (index.html, style.css, app.js)
├── docs/DECISIONS.md       # 설계 결정 기록 (기준·근거·시연 구성)
├── Deliverable/            # 단계별 산출물 문서 (제안서 ~ 구현서)
├── test_*.py               # 기존 검증 스크립트 5종 (python test_xxx.py)
├── tests/                  # pytest 테스트 (스크립트 5종 + 단위 테스트)
├── evaluation/             # 정량 평가 (시연 벤치마크, 홀드아웃)
├── results/                # 평가 결과 (자동 생성)
├── .github/workflows/      # CI (tests.yml), 채점 기간 서버 깨우기 (keepalive.yml)
├── pyproject.toml          # ruff·pytest·coverage 설정
├── LICENSE                 # MIT (코드에만 적용)
├── render.yaml             # 배포 설정
├── requirements.txt        # 전체 (데이터 준비 포함)
├── requirements-dev.txt    # 테스트·린트 도구
└── requirements-server.txt # 서버 구동용 최소
```

---

## 📚 참고문헌

1. Burns ML, Saager L, Cassidy RB, et al. Association of Anesthesiologist Staffing Ratio With Surgical Patient Morbidity and Mortality. *JAMA Surg.* 2022;157(9):807-815. doi:10.1001/jamasurg.2022.2804
2. Schmid F, Goepfert MS, Franz F, et al. Reduction of clinically irrelevant alarms in patient monitoring by adaptive time delays. *J Clin Monit Comput.* 2017;31(1):213-219. doi:10.1007/s10877-015-9808-2
3. Tremper KK, Mace JJ, Gombert JM, et al. Design of a Novel Multifunction Decision Support Display for Anesthesia Care: AlertWatch® OR. *BMC Anesthesiol.* 2018;18:16. doi:10.1186/s12871-018-0478-8
4. Sessler DI, Bloomstone JA, Aronson S, et al. Perioperative Quality Initiative consensus statement on intraoperative blood pressure, risk and outcomes for elective surgery. *Br J Anaesth.* 2019;122(5):563-574. doi:10.1016/j.bja.2019.01.013
5. Ehrenfeld JM, Funk LM, Van Schalkwyk J, et al. The incidence of hypoxemia during surgery: evidence from two institutions. *Can J Anesth.* 2010;57:888-897.
6. National Institute for Health and Care Excellence. Hypothermia: prevention and management in adults having surgery (CG65). 2008, updated 2016.
7. Abbott TEF, Pearse RM, Archbold RA, et al. A Prospective International Multicentre Cohort Study of Intraoperative Heart Rate and Systolic Blood Pressure and Myocardial Injury After Noncardiac Surgery: Results of the VISION Study. *Anesth Analg.* 2018;126(6):1936-1945.
8. OpenAnesthesia. ACLS: Bradycardia and Tachycardia. https://www.openanesthesia.org/keywords/acls-bradycardia-and-tachycardia/
9. Way M, Hill GE. Intraoperative End-Tidal Carbon Dioxide Concentrations: What Is the Target? *Anesthesiol Res Pract.* 2011;2011:271539.
10. Bruhn J, Bouillon TW, Shafer SL. Electromyographic activity falsely elevates the bispectral index. *Anesthesiology.* 2000;92:1485-1487.
11. Anesthesiology Control Tower — TECTONICS trial (NCT03923699), *Br J Anaesth.* 2024.
12. 서울아산병원 저혈압 예측 AI. *IEEE Transactions on Neural Networks and Learning Systems*, 2023.
13. 국내 인력 현황: 보건복지부 (2024.8), 중앙일보 (2024.8), 메디게이트뉴스 (2023) — 확인 기록은 `docs/DECISIONS.md` D-13

## 📊 데이터 출처 및 라이선스
- VitalDB — 서울대학교병원 공개 수술 중 생체신호 데이터셋 (https://vitaldb.net). 데이터 이용 시 VitalDB 이용 약관을 따릅니다.
- 라이선스: **코드는 MIT**([`LICENSE`](LICENSE)), **VitalDB 데이터(`demo/` 시연 구간 포함)는 VitalDB 이용 약관**을 따릅니다.
