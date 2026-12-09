<a id="top"></a>

# 💉 AI-Addict: 다중 수술방 마취 안전감시 플랫폼

[![tests](https://github.com/KYU-SW/AI-Addict/actions/workflows/tests.yml/badge.svg)](https://github.com/KYU-SW/AI-Addict/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](.python-version)
[![시연 사이트](https://img.shields.io/badge/demo-ai--addict--xdso.onrender.com-46E3B7.svg)](https://ai-addict-xdso.onrender.com)

**마취 전문의 한 명이 여러 수술방을 맡을 때, 가짜 경보를 걸러내고 "지금 먼저 가야 할 방"을 근거와 함께 알려 주는 규칙 기반 멀티 에이전트 감시 시뮬레이터입니다.**

<sub>Multi-Operating-Room Anesthesia Safety Monitoring Platform (Multi-Agent System)</sub>

> ⚠️ 본 프로젝트는 공개 데이터셋 기반의 **연구·교육용 시뮬레이션**입니다. 실제 임상 환경에서 사용할 수 없으며, 의료진의 판단이나 마취 행위를 대신하지 않습니다.

🌐 **시연 사이트:** https://ai-addict-xdso.onrender.com (보기 전용, 무료 서버라 첫 접속 시 30초\~1분 로딩)

🎤 **기말 발표 자료 (PPT, 2026-12-10):** [v1.0.0 릴리스](https://github.com/KYU-SW/AI-Addict/releases/tag/v1.0.0)에 첨부 · [바로 받기 (.pptx, 27MB)](https://github.com/KYU-SW/AI-Addict/releases/download/v1.0.0/AI-Addict_Final_Presentation_2026-12-10.pptx) — 시연 영상(2분 12초)이 들어 있어 파일이 커서 저장소 대신 릴리스에 올렸습니다.

![중앙 화면: OR-3 저혈압 위험(빨강)이 1위, OR-2는 BIS 0을 센서 문제로 분류](docs/images/01-dashboard.png)
<sub>중앙 화면 (시연 7:18). 왼쪽 '우선순위 감시'에서 OR-3 저혈압 위험(빨강)이 1위이고, BIS가 0으로 떨어진 OR-2는 의료 경보 대신 '센서 점검'으로 분류되어 맨 아래에 있습니다. 촬영 방법: [`docs/images/README.md`](docs/images/README.md)</sub>

## ⏱ 30초 요약

| | |
|---|---|
| **문제** | 전문의 한 명이 여러 방을 동시에 맡으면 모든 모니터를 볼 수 없고, 수술 중 경보의 대부분은 임상적으로 무관해(Schmid 2017: 71.84%) 진짜 경보를 놓치기 쉽습니다. 국내 마취통증의학과 전문의 1인당 월평균 마취시간은 153.4시간입니다(심평원 3차 평가, 2023년 1\~3월 진료분). |
| **해결** | 방마다 둔 감시 에이전트가 지속시간 규칙·잡음 필터·BIS 센서 감별로 가짜 경보를 거르고, 중앙 감독 에이전트가 4개 방을 위험 단계가 역전되지 않는 점수로 정렬합니다. 걸러낸 이유는 사건마다 남깁니다. |
| **결과 ①** | 시연 4건(16분)에서 경보 **65회 → 11회 (83.1% 감소)** — 같은 임계값만 쓴 원시 기준 대비 |
| **결과 ②** | 시연에 쓰지 않은 사건 10건(저혈압 4·BIS 이탈 6)을 **모두 탐지**, 지연 중앙값 저혈압 21초·BIS 58초 |
| **결과 ③** | BIS 센서 잡음 사건 16건 중 **15건을 빨강 경보 없이 '센서 점검'으로 분류** |

수치 출처: [`results/benchmark.md`](results/benchmark.md), [`results/holdout.md`](results/holdout.md) (아래 [성능 평가 결과](#performance)).

> 📝 2026-12-08 교수님 AI 채점 지적과 대응: [`docs/review-response-2026-12-08.md`](docs/review-response-2026-12-08.md)

<a id="quickstart"></a>
## ⚡ 빠른 시작

Python 3.13 기준입니다 ([`.python-version`](.python-version)).

```bash
pip install -r requirements.txt -r requirements-dev.txt   # 설치 (전체 + 테스트 도구)
python main.py                                             # 실행 → http://localhost:8000
pytest && ruff check . && python evaluation/run_demo_benchmark.py --check   # 테스트·린트·벤치마크 재현
```

- 시연 사이트: https://ai-addict-xdso.onrender.com (보기 전용)
- 시험 재현 보고서 (측정 커밋·환경·통과 수·커버리지): [`results/test-report.md`](results/test-report.md)
- 자세한 실행·배포 방법: [실행 방법](#run)

## 목차
0. [빠른 시작](#quickstart)
1. [이 프로젝트가 왜 필요한가](#why) (국내 현황 · 해외 연구 근거)
2. [팀원 및 역할](#team) · [팀원별 기여](#contributions-by-member) · [AI 도구로 작성한 PR](#ai-prs)
3. [주요 기능](#features) · [시연 시나리오](#scenario)
4. [성능 평가 결과](#performance) · [라벨과 경보 조건의 차이](#label-limits) · [현장 경보 부담](#alarm-burden)
5. [핵심 기여](#contributions)
6. [설계](#design) · [왜 규칙 기반 에이전트인가](#why-rules)
7. [판단 기준](#criteria)
8. [기존 연구·유사 프로젝트와의 차이](#related)
9. [안전·보안 설계](#safety) · [한계 및 향후 과제](#limitations) · [Roadmap](#roadmap)
10. [실행 방법](#run) (테스트·정량 평가·배포)
11. [단계별 산출물](#deliverables) · [협업 방식](#collaboration) · [AI 도구 활용](#ai-tools)
12. [기술 스택](#stack) · [프로젝트 구조](#structure) · [Acknowledgments](#acknowledgments) · [참고문헌](#references) · [데이터 출처 및 라이선스](#license)

---

<a id="why"></a>
## 📌 이 프로젝트가 왜 필요한가

### 1. 마취 전문의 한 명이 여러 수술방을 동시에 책임지는 현실

#### 국내 현황
- **업무량:** 심평원 3차 마취 적정성 평가(2023년 1\~3월 진료분, 마취료 30건 이상 청구한 상급종합병원·종합병원·병원)에서 마취통증의학과 **전문의 1인당 월평균 마취시간은 153.4시간**이었습니다. 종별로 상급종합병원 178.6시간, 종합병원 127.4시간, 전문병원 203.5시간이고, 2차 평가(2021년) 149.8시간보다 3.6시간 늘었습니다. 기관별로는 8.4\~531.2시간으로 차이가 큽니다 [[21]](#references).
  - 이 값은 전문의 1명이 한 달에 맡은 **마취 시간의 합**입니다. 같은 시각에 몇 개 방을 맡았는지는 이 평가에 없습니다.
- **여러 병원을 오가는 근무:** 2개 이상 의료기관에서 동시에 근무한 마취통증의학과 전문의는 **369명**(2026년 3월 말)이고, 2023년 299명 → 2024년 331명 → 2025년 366명으로 늘었습니다. 2025년 말 기준 1명이 14곳에서 근무한 사례도 있었습니다 (YTN 2026-06-09 보도, 자료 제공: 서미화 의원실) [[22]](#references).
  - 이것은 **여러 병원을 오가는 근무**에 대한 수치이며, **한 병원 안에서 여러 수술방을 동시에 맡는 것**과는 다릅니다. 후자의 빈도에 대한 공식 통계는 없습니다.
- 국내 마취통증의학과 전문의 5,453명 중 종합병원급 이상에서 일하는 인원은 1,867명(34%)뿐입니다 (보건복지부, 2024.8) [[13]](#references).
- 2024년 전공의 이탈 이후 수술방 40\~50%가 닫혔고, 가장 큰 이유로 마취과 인력 부족이 꼽혔습니다 (중앙일보 2024.8, 복지부 설명자료 인용) [[19]](#references).
- 인력이 부족한 병원에서는 '1인 1수술방' 원칙과 달리 전문의 1명이 여러 수술방을 맡는 경우가 보도되고 있습니다 (메디게이트뉴스, 2023.7) [[20]](#references). 빈도에 대한 공식 통계는 없습니다.

> 국내 수치의 원문 확인 기록은 [`docs/DECISIONS.md`](docs/DECISIONS.md) D-13에 있습니다.

#### 해외 연구 근거 — 동시에 맡는 방이 늘수록 환자 위험이 커진다
- 미국 23개 병원 수술 자료 분석에서, 마취 전문의가 **3\~4개 수술을 겹쳐 맡으면** 1\~2개를 맡을 때보다 합병증·사망률이 **5.06% → 5.75%로 증가**했습니다 (Burns et al., *JAMA Surgery* 2022 [[1]](#references)).
- 이 수치는 미국 병원의 감독 체계에서 나온 값이라 국내 근무 형태에 그대로 옮길 수 없습니다. 국내 수치는 위 '국내 현황'을 봅니다.
- 한 사람이 모든 방의 모니터를 동시에 볼 수 없으니, **어느 방부터 봐야 하는지**를 빨리 아는 것이 중요합니다.

### 2. 경보가 너무 많으면 진짜 경보를 놓친다 (경보 피로)
- 수술 중 기준값만으로 울린 경보 4,893건 중 **71.84%가 임상적으로 무관**했고, 대부분 기준을 살짝·잠깐 벗어난 경우였습니다. 지연 시간을 두자 경보가 진짜일 확률(양성예측도)이 **28.16% → 46.15%로** 올랐습니다 (Schmid et al., *J Clin Monit Comput* 2017).
- 가짜 경보가 쌓이면 의료진이 경보에 둔감해지고, 진짜 경보에 늦게 반응하게 됩니다.

### 그래서 AI-Addict는
수술방마다 배치된 감시 에이전트가 **가짜 경보(센서 문제·순간 잡음)를 걸러내고**, 중앙 감독 에이전트가 4개 방을 위험도 순으로 정렬해
**"지금 의사가 먼저 가야 할 방"** 을 알려줍니다.

> 이 시스템은 의사를 줄이기 위한 도구가 아니라, **이미 여러 방을 맡은 의사가 놓치는 순간을 줄이기 위한 도구**입니다.
> 투약 조정은 **제안만** 하며, 모든 의학적 판단과 처치는 전문의가 직접 승인·수행합니다.

실제 수술방 대신 서울대학교병원 공개 데이터셋 **VitalDB**의 실제 수술 기록 4건을 재생해 **가상 수술방 4개**를 구성합니다.

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="team"></a>
## 👥 팀원 및 역할

| 이름 | 역할 | 담당 |
|:----:|:----:|------|
| [김민혁](https://github.com/rlaalsgur187) | PM | 프로젝트 총괄, 일정·요구사항 관리, 저장소 분석과 오류 수정·품질 개선, 교수님 AI 채점 피드백 분석·반영, 발표, 시연 영상 제작, 시연 운영 |
| [류광민](https://github.com/ssy9884-ux) | QA | 실제 VitalDB 데이터 연동·시연 구간 검증, 재생기 ↔ 에이전트 연결 |
| [이준용](https://github.com/leejunyong06) | CM | 형상 관리(저장소·브랜치·산출물 버전), 단계별 산출물 문서 관리 |
| [이민준](https://github.com/MANBI049) | ENG | 멀티 에이전트·경보 판단 로직 구현, 실시간 대시보드, 서버 배포 |

> PM: Project Manager · QA: Quality Assurance · CM: Configuration Manager · ENG: Engineer / 이름을 누르면 GitHub로 이동합니다. 작업 절차는 [`CONTRIBUTING.md`](CONTRIBUTING.md).

<a id="contributions-by-member"></a>
### 팀원별 기여

`git log`와 PR 기록으로 확인되는 것만 적었습니다. 근거를 누르면 해당 커밋·PR로 이동합니다.

| 이름 | GitHub | 역할 | 한 일 | 근거 |
|:---:|---|:---:|---|---|
| 이민준 | [MANBI049](https://github.com/MANBI049) | ENG | 멀티 에이전트 감시 시스템 첫 구현 | [`f2b0581`](https://github.com/KYU-SW/AI-Addict/commit/f2b0581) |
| | | | 우선순위 점수 역전 수정, 급변 잡음 필터, SQI·뇌파 센서 감별, 문헌 기반 투약 규칙 | [`18862f9`](https://github.com/KYU-SW/AI-Addict/commit/18862f9) |
| | | | Render 배포 설정, 보기 전용 모드 | [`8da4f63`](https://github.com/KYU-SW/AI-Addict/commit/8da4f63) |
| | | | 실제 데이터 검증 반영 (우선순위 점수 보정, 빨강→노랑 경보 연속 등) | [`1dc8258`](https://github.com/KYU-SW/AI-Addict/commit/1dc8258) |
| | | | 경보 억제 내역 화면 (센서 잡음·일시 이탈 분류, 판단 근거 표시) | [`d45f919`](https://github.com/KYU-SW/AI-Addict/commit/d45f919) |
| | | | 홀드아웃 평가 실측 (26건) | [`71d7c38`](https://github.com/KYU-SW/AI-Addict/commit/71d7c38) |
| | | | v1.0.0 태그·릴리스 | [v1.0.0](https://github.com/KYU-SW/AI-Addict/releases/tag/v1.0.0) |
| 류광민 | [ssy9884-ux](https://github.com/ssy9884-ux) | QA | 케이스 선정, 재생기, 확인 화면, 설계 기록 | [`8c11dbc`](https://github.com/KYU-SW/AI-Addict/commit/8c11dbc) |
| | | | 재생기 ↔ 에이전트 연동 | [`6336757`](https://github.com/KYU-SW/AI-Addict/commit/6336757) |
| | | | 수술방별 뇌파 δ·α·β 대역 패널 | [`c3a203e`](https://github.com/KYU-SW/AI-Addict/commit/c3a203e) |
| | | | 실제 VitalDB 시연 구간(`demo/`), 512MB 서버 대응 | [`749eaad`](https://github.com/KYU-SW/AI-Addict/commit/749eaad) |
| | | | 산출물 14종 QA 검토·승인 표 기입 | [PR #26](https://github.com/KYU-SW/AI-Addict/pull/26) |
| 이준용 | [leejunyong06](https://github.com/leejunyong06) | CM | 저장소 생성 | [`932b460`](https://github.com/KYU-SW/AI-Addict/commit/932b460) |
| | | | 단계별 산출물 hwp 등록, 개정판으로 교체 | [`0a589cd`](https://github.com/KYU-SW/AI-Addict/commit/0a589cd) · [`b62ba41`](https://github.com/KYU-SW/AI-Addict/commit/b62ba41) |
| | | | 문서·산출물 경로의 기본 리뷰어 (CODEOWNERS) | [`.github/CODEOWNERS`](.github/CODEOWNERS) |
| 김민혁 | [rlaalsgur187](https://github.com/rlaalsgur187) | PM | AI 도구(Claude Code)로 작업을 지시하고 검토한 PR 7건 — 정합성 정리, 테스트·CI·정량 평가, README·협업 문서, 릴리스 준비, 홀드아웃 독립성, 산출물 요약본, 경보 기준 출처 (아래 표) | [#15](https://github.com/KYU-SW/AI-Addict/pull/15) · [#17](https://github.com/KYU-SW/AI-Addict/pull/17) · [#18](https://github.com/KYU-SW/AI-Addict/pull/18) · [#19](https://github.com/KYU-SW/AI-Addict/pull/19) · [#22](https://github.com/KYU-SW/AI-Addict/pull/22) · [#25](https://github.com/KYU-SW/AI-Addict/pull/25) · [#27](https://github.com/KYU-SW/AI-Addict/pull/27) |
| | | | PM 활동 기록 (날짜·결과물) | [`docs/activities.md`](docs/activities.md) |
| | | | 기말 발표 시연 영상 제작 (2분 12초) | [v1.0.0 릴리스 첨부](https://github.com/KYU-SW/AI-Addict/releases/download/v1.0.0/AI-Addict_Demo_Video_2026-12-10.mp4) |

<a id="ai-prs"></a>
### AI 도구(Claude Code)로 작성한 PR

아래 PR의 커밋 중 작성자가 `Claude`로 표시된 47개는 김민혁이 Claude Code로 작업을 지시하고 검토한 것입니다. 내용은 PR마다 `git log <병합커밋>^1..<병합커밋>^2`로 실제 커밋을 보고 요약했습니다.
PR은 GitHub에서 이민준(MANBI049) 계정으로 열고 병합했습니다(#15만 류광민 병합). 커밋 작성자 표시(`Claude`)와 PR 계정은 아래 표에 그대로 적었습니다.

| PR | 내용 | 커밋 | 맡은 사람 | PR 개설 / 병합 계정 |
|---|---|---|---|---|
| [#15](https://github.com/KYU-SW/AI-Addict/pull/15) | 1단계 정합성: 투약 제안 라벨·TCI 농도 표시를 실제 동작에 맞춤, 이벤트 기록 5,000건 제한, config 근거 표기 정정, MIT 라이선스·`.gitignore`, 문서·테스트 문구 정정 | Claude 10 | 김민혁 | MANBI049 / ssy9884-ux |
| [#17](https://github.com/KYU-SW/AI-Addict/pull/17) | 2단계 테스트·정량 평가: pytest·ruff 도입, 경보 규칙·우선순위·투약 안전·API 보안 단위 테스트, GitHub Actions CI, 시연 벤치마크·홀드아웃 평가 스크립트 | Claude 10 (+ 이민준 홀드아웃 실측 `71d7c38`) | 김민혁 | MANBI049 / MANBI049 |
| [#18](https://github.com/KYU-SW/AI-Addict/pull/18) | 3단계 문서·협업: README 재구성(스크린샷·30초 요약·설계 다이어그램), 산출물 10종 요약본, 요구사항 추적표, CONTRIBUTING·PR/이슈 양식·CODEOWNERS·CHANGELOG, 화면의 연구·교육용 표지와 테스트, 단계 교체·타이머 초기화 측정 | Claude 16 (+ 이민준 홀드아웃 재실행 `274b332`) | 김민혁 | MANBI049 / MANBI049 |
| [#19](https://github.com/KYU-SW/AI-Addict/pull/19) | v1.0.0 릴리스 노트, CI 액션 버전 갱신 | Claude 2 | 김민혁 | MANBI049 / MANBI049 |
| [#22](https://github.com/KYU-SW/AI-Addict/pull/22) | 홀드아웃 독립성 팀 확인 결과·BIS 5분 근거 명시, 범위 표기(\~) 취소선 오류 수정 | Claude 4 | 김민혁 | MANBI049 / MANBI049 |
| [#25](https://github.com/KYU-SW/AI-Addict/pull/25) | 산출물 개정판(v1.0.0 기준) 요약본 14종, README 산출물 표·추적표 갱신 | Claude 3 | 김민혁 | MANBI049 / MANBI049 |
| [#27](https://github.com/KYU-SW/AI-Addict/pull/27) | 경보 기준 표 근거마다 참고문헌 번호 연결·서지 보완, D-09 출처 재확인 기록 | Claude 2 | 김민혁 | MANBI049 / MANBI049 |

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="features"></a>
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

| 방 상세 (OR-2, BIS 0인데 뇌파는 살아 있음) | 경보 억제 내역 | 통계 요약 |
|:---:|:---:|:---:|
| ![방 상세](docs/images/02-room-detail.png) | ![경보 억제 내역](docs/images/03-suppression.png) | ![통계 요약](docs/images/04-summary.png) |
| BIS 0·SQI 2%인데 δ·α·β 비율과 60초 추세는 이어지고 있음 → 센서 확인 필요 | OR-2 센서 불량, OR-1·OR-3 동맥관 세척을 근거와 함께 기록 | 경보 수, 투약 제안 처리, 방별 현재 상태 |

<a id="scenario"></a>
### 🎬 시연 시나리오 (실제 VitalDB 16분 구간)

| 방 | 케이스 성격 | 시연에서 보여줄 것 |
|----|------------|------------------|
| OR-1 | 혈역학 안정, 경도 저체온(35.3°C) | 동맥관 세척으로 MAP가 튀어도 위험 경보 없음. 체온 주의만 있고, 급한 경보(MAP·BIS·HR)가 있는 방보다 앞서지 않음 |
| OR-2 | 안정, BIS 순간 0 | 센서 문제로 판정해 의료 경보 억제. 원시 뇌파는 정상임을 상세 화면에서 확인 |
| OR-3 | 수술 중 저혈압 | MAP 65 미만 1분 → 주의, 55 미만 → 위험·응급, 우선순위 1위 |
| OR-4 | BIS 목표 범위 이탈(각성 위험) | OR-3 회복 후 1위로 교체되는 장면 |

![OR-3 저혈압 회복 뒤 OR-4가 1위로 바뀌는 장면](docs/images/05-priority-switch.gif)
<sub>OR-3 저혈압이 회복된 뒤 OR-4(BIS 목표 범위 이탈)가 '우선순위 감시' 1위로 올라가는 장면 (약 20초, 1배속).</sub>

- OR-1은 다른 방에도 체온 주의만 있을 때(약 3:26\~4:46, 5:12\~5:26) 점수가 같아 방 번호 순으로 1위에 표시됩니다. 이때도 급한 경보가 있는 방보다 앞서지는 않습니다.
- 시각은 `python test_demo_clips.py` 실행 결과(2026-11-30 코드 기준)입니다. OR-3 회복 후 OR-4가 1위로 바뀌는 시각은 12:05이고, OR-4는 BIS 목표 범위 이탈이 5분을 넘는 15:56에 빨강이 됩니다.
- 상단 **시연 구간 바로가기** 버튼으로 각 장면 10초 전으로 이동할 수 있습니다. 구간 이동은 지속시간 타이머를 새로 시작하므로, 처음부터 재생한 시각과 몇 초 다를 수 있습니다. 상세 타임라인은 `docs/DECISIONS.md` D-07(변경 표) 참고.

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="performance"></a>
## 📊 성능 평가 결과

두 가지로 측정했습니다. 모든 수치는 아래 명령의 실제 출력이며, 원본 코드는 그대로 두고 `config.py` 값만 잠시 바꿔 비교 조건을 만들었습니다 ([`evaluation/common.py`](evaluation/common.py)).

```bash
python evaluation/run_demo_benchmark.py          # 시연 4건 → results/benchmark.md (CI가 재현 여부를 매번 확인)
python evaluation/run_holdout.py                 # 시연에 안 쓴 사건 26건 → results/holdout.md (VitalDB 다운로드 필요, CI 제외)
python evaluation/run_holdout.py --offline       # 이미 받아 둔 eval_cache/로 다시 계산
```

### 1. 시연 4건 (16분 × 4개 방) — [`results/benchmark.md`](results/benchmark.md)

| 조건 | 경보 수 | 빨강 경보 | 원시 기준 대비 |
|---|---:|---:|---:|
| ① 원시 기준 (같은 임계값, 지속시간·필터 없음) | 65 | 7 | 기준 |
| ② 지속시간 규칙만 (잡음 필터·센서 감별·세척 지연 끔) | 17 | 8 | −73.8% |
| ③ **전체 시스템** | **11** | **2** | **−83.1%** |
| ④-b 센서 감별만 끔 | 12 | 3 | −81.5% |
| ④-c 동맥관 세척 지연만 끔 | 15 | 6 | −76.9% |

| 핵심 사건 (③ 전체 시스템) | 결과 |
|---|---|
| OR-3 저혈압 (사건 시작 5:00) | 26초 뒤 노랑, 6:50 빨강, 사건 진행 중 1위 비율 **96.3%** (② 지속시간만: 87.6%) |
| OR-4 BIS 이탈 (9:00) | 46초 뒤 노랑, 5분 지속 후 15:56 빨강 |
| OR-2 BIS 센서 문제 (7:00) | 6:48에 센서 점검으로 분류, **빨강 0회, 1위 0%** (센서 감별을 끄면 7:00 빨강, 1위 55.0%) |

- 걸러낸 사건 31건: 일시 이탈 27, 동맥관 세척 3, 센서 문제 1. 투약 조정 제안 15건 중 11건은 응급 진입으로 자동 취소.
- 4건은 시연용으로 **고른** 사례라 일반화 근거가 아닙니다.

### 2. 홀드아웃 26건 — [`results/holdout.md`](results/holdout.md)
`data/events_shortlist.csv`에서 시연·예비 케이스 6개를 뺀 사건입니다. 사건 정의는 케이스 선정 때 쓴 D-06 라벨이며, 결과가 나빠도 기준·라벨을 바꾸지 않았습니다.

| 사건 유형 | 건수 | 결과 | 지연 중앙값 |
|---|---:|---|---:|
| 저혈압 (MAP 60 미만 5분 이상) | 4 | 탐지 4/4, 빨강까지 3건 | 0:21 |
| BIS 이탈 (BIS 65 이상 3분 이상) | 6 | 탐지 6/6 | 0:58 |
| 잡음 (SQI 50 미만 2분 이상) | 16 | 빨강 없이 센서 점검 분류 15/16 (case 2357은 BIS 빨강) | 0:00 |

- 라벨 외 경보: 시간당 **7.21건** (같은 구간 원시 기준 64.04건). 라벨은 케이스마다 사건 1개만 표시하므로 라벨 외 경보가 모두 가짜 경보는 아닙니다.
- BIS 이탈 6건 중 2건(case 4040 3:23, 6254 3:04)은 다른 4건(0:47\~0:59)보다 크게 늦었습니다. 이 2건만 **사건 시작 뒤에 노랑 타이머가 초기화**됐습니다(각 3회). 4040은 BIS가 39·57·39초 동안 기준 밖에 있다가 1·6·6초 정상 범위로 돌아와 1분 타이머가 매번 처음부터 다시 시작됐고, 6254는 21·22·53초 이탈 뒤 4·15·16초 돌아왔습니다. 나머지 4건은 초기화가 모두 사건 시작 전이었습니다 (`results/holdout.json`의 `resets_before_alarm`, `t_rel_s` 양수 항목).

<a id="label-limits"></a>
#### 라벨과 경보 조건은 다르다
홀드아웃의 사건 라벨(D-06)은 **케이스를 고르기 위한 엄격한 기준**이고, 시스템의 노랑 경보 조건과 다릅니다.

| 사건 | D-06 라벨 | 시스템 노랑 조건 |
|---|---|---|
| 저혈압 | MAP 60 미만 5분 | MAP 65 미만 1분 |
| BIS 이탈 | BIS 65 이상 3분 | 40\~60 밖 1분 |
| 잡음 | SQI 50 미만 2분 | SQI 50 미만이면 센서 점검 |

- 라벨 사건은 정의상 시스템 노랑 조건도 만족합니다(MAP 60 미만이면 65 미만이고, 5분이면 1분을 넘음. BIS 65 이상이면 40\~60 밖). 그래서 위 **탐지율(4/4·6/6)은 규칙이 의도대로 동작하는지 보는 확인이지 임상 민감도가 아닙니다.**
- 의미 있는 지표는 **지연 시간**(라벨 시작 대비 경보 시각)과 **라벨 외 경보**(라벨 사건 밖에서 울린 경보)입니다.
- 라벨은 케이스마다 사건 1개만 표시하므로 라벨 외 경보가 모두 오경보는 아닙니다. 라벨 외 경보 중 어느 것이 진짜 이상인지는 아래 독립 검증 없이는 알 수 없습니다.
- 독립 검증(판독자 2명 블라인드 판독, 의료진 검토)은 하지 않았습니다. 절차는 [Roadmap](#roadmap)에 적었습니다.

<a id="alarm-burden"></a>
#### 현장 경보 부담 (전문의 1명 기준 환산)
홀드아웃은 26개 수술의 40분 구간(사건 시작 15분 전 \~ 25분 후)을 각각 한 방으로 재생한 결과입니다 (총 17.33시간, `results/holdout.json`의 `total_hours`). 전문의 1명이 **4개 방을 동시에 맡고, 4개 방 모두 이 홀드아웃 구간과 같은 경보 빈도라고 가정**하면:

| 기준 | 방당 시간당 | × 4개 방 | 전문의 1명 기준 |
|---|---:|---:|---:|
| 라벨 외 경보 (전체 시스템) | 7.21건 | 7.21 × 4 | **시간당 28.84건** (약 2.1분에 1건) |
| 라벨 외 경보 (원시 기준, 같은 구간) | 64.04건 | 64.04 × 4 | **시간당 256.16건** (약 14초에 1건) |

- 방당 값은 [`results/holdout.md`](results/holdout.md)의 값을 그대로 썼습니다 (125건 / 17.33시간 = 7.21). 4개 방을 실제로 동시에 재생해 잰 값이 아니라 **방당 평균을 4배 한 환산값**이며, 서로 다른 시각·환자의 구간을 더한 가정입니다.
- 라벨 외 경보에는 실제 이상(체온·심박 등)에 대한 정당한 경보도 들어 있으므로, 이 값은 '오경보 부담'이 아니라 '전문의가 받는 경보 수'입니다. 임상 사건 라벨과 현장 경보 부담은 독립 검증이 필요합니다.

### 경보를 세는 기준
| 용어 | 정의 | 시연 ③ 전체 시스템 | 홀드아웃 26건 |
|---|---|---:|---:|
| **경보 (사건)** | 한 지표가 경보 없음 → 경보 상태가 될 때 1회. 이 README와 위 표의 기준 | 11 | 142 |
| 단계 교체 | 같은 사건 안에서 노랑↔빨강이 바뀐 횟수 | 5 (OR-3 MAP 4, OR-4 BIS 1) | 165 (HR 83, MAP 62, BIS 20) |
| ALERT 이벤트 | 감시 에이전트가 발행한 경보 메시지 수 = 사건 + 단계 교체 | 16 | 307 |
| 노랑 타이머 초기화 | 노랑 조건이 지속시간(1분)을 채우기 전에 값이 정상 범위로 돌아와 타이머가 처음부터 다시 시작된 횟수 | 54 (그중 OR-4 BIS 11회, 7회는 정상 범위에 10초 이하 머묾) | 탐지 전(사건 시작 60초 전 \~ 첫 경보) 26회, 그중 19회가 10초 이하 복귀 |

PR #16에서 보고된 '전체 시스템 16회'는 위 ALERT 이벤트 수와 같은 값입니다. 홀드아웃의 단계 교체는 HR이 가장 많은데, HR 위험 기준(120 초과·40 미만)에는 지속시간이 없어 기준 근처에서 노랑↔빨강이 자주 바뀌기 때문입니다 (규칙은 그대로 두고 측정만 함). 정의: [`evaluation/common.py`](evaluation/common.py), 측정 테스트: [`tests/test_eval_counting.py`](tests/test_eval_counting.py).

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="contributions"></a>
## 🏆 핵심 기여

| 기여 | 무엇을 했나 | 구현 | 테스트 | 실측 |
|---|---|---|---|---|
| **1. BIS 센서 탈락 감별** | BIS 0을 바로 "뇌파 억제 응급"으로 보지 않고, SQI와 원시 뇌파 δ·α·β를 함께 봐서 센서 문제를 걸러냄 | [`agents/room_monitor.py`](agents/room_monitor.py) `process`(SQI 게이트), `_evaluate_threshold`(BIS 0 감별), [`core/models.py`](core/models.py) `_compute_eeg_bands_from_wave` | `tests/test_room_monitor_rules.py` `test_low_sqi_is_sensor_check_not_red`, `test_bis_zero_with_suppressed_eeg_is_real_red` | OR-2: BIS 0인 47초 동안 δ 중앙값 50.2%(21.9\~65.7%, 46/47초가 30% 이상) → 빨강 0회. 홀드아웃 잡음 15/16 |
| **2. 설명 가능한 경보 억제** | 경보를 왜 안 냈는지(일시 이탈·동맥관 세척·순간 잡음·센서 불량)를 사건마다 값·지속시간·근거 문장으로 남기고 화면에서 보여 줌 | `agents/room_monitor.py` `_record_suppression`, [`main.py`](main.py) `/api/suppressions`, [`static/app.js`](static/app.js) `renderSuppressionList` | `test_short_excursion_is_suppressed_as_transient`, `test_short_high_map_is_classified_as_flush_without_red`, `test_impossible_map_value_is_rejected_as_artifact` | 시연 16분에 31건 기록. 세척 지연을 끄면 경보 11 → 15, 빨강 2 → 6 |
| **3. 단계 비역전 다중 방 우선순위** | 빨강 100·노랑 20·센서 5 기본점수에 지표 위급도와 '위급도 비율을 곱한' 지속시간 보너스를 더해, 오래된 덜 급한 경보가 새 급한 경보를 앞지르지 못하게 함 | [`agents/supervisor.py`](agents/supervisor.py) `process`, `_alert_score_bonus`, [`config.py`](config.py) | `tests/test_supervisor_priority.py` `test_tier_scores_cannot_overlap`, `test_new_red_outranks_long_yellow`, `test_urgent_parameter_outranks_long_low_urgency_yellow` | OR-3 저혈압 중 1위 96.3%, OR-2 센서 문제 중 1위 0%, OR-3 회복 후 12:05 OR-4로 교체 (`test_demo_clips.py`) |

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="design"></a>
## 🧠 설계

### 시스템 구조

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

### 1틱(1초) 처리 순서
`main.py`의 `simulation_loop` → `_process_single_tick` 기준입니다. 에이전트는 서로를 직접 부르지 않고 이벤트 버스(`core/event_bus.py`)로만 메시지를 주고받습니다.

```mermaid
sequenceDiagram
    autonumber
    participant L as main.py 루프
    participant R as 재생기
    participant M as 감시 에이전트
    participant D as 투약 제안 에이전트
    participant B as 이벤트 버스
    participant S as 감독 에이전트
    participant W as 기록 에이전트·대시보드
    loop 방 1~4
        L->>R: get_vitals(방, 틱)
        R-->>L: 1초 생체신호 (10초 넘게 값이 없으면 None)
        L->>M: process(생체신호)
        M->>B: VITAL_UPDATE · ALERT / ALERT_CLEARED · SENSOR_ALERT · SUPPRESSION
        B->>S: 방 상태 갱신
        L->>D: process(생체신호, 감독이 가진 방 상태)
        D->>B: DRUG_SUGGESTION (조건 충족 시)
        B->>S: 대기 제안 등록
    end
    L->>S: process(틱)
    S->>B: PRIORITY_UPDATE · EMERGENCY · SUGGESTION_CANCELLED
    L->>B: SYSTEM (틱 진행)
    Note over B,W: 버스에 올라온 모든 이벤트는 기록 에이전트(전체 구독)와 접속 중인 대시보드(WebSocket)로 함께 전달
```

### 경보 상태 전이 (지표 하나 기준)
`agents/room_monitor.py` `_handle_alert_state` 기준입니다.

```mermaid
stateDiagram-v2
    state "정상" as G
    state "대기 (노랑 조건, 타이머 진행)" as P
    state "노랑 경보" as Y
    state "빨강 경보" as R
    [*] --> G
    G --> P: 주의 범위 이탈
    P --> G: 지속시간 전에 복귀
    P --> Y: 1분 지속 (SpO₂ 2분)
    G --> R: 위험 범위
    P --> R: 위험 범위
    Y --> R: 위험 범위 또는 BIS 이탈 5분
    R --> Y: 호전, 주의 범위
    Y --> G: 정상 복귀
    R --> G: 정상 복귀
```

- 대기 중 정상으로 돌아온 이탈이 5초 이상이었으면 '일시 이탈'로 억제 내역에 남습니다. 빨강에서 호전하면 경보를 끊지 않고 노랑으로 낮추고, 정상 복귀 시 `ALERT_CLEARED`를 발행합니다.
- 위험 범위인데 바로 빨강이 되지 않는 예외: SpO₂ 85% 이하는 2분 지속, MAP 130 초과는 60초 지속(그 전에 끝나면 '동맥관 세척'으로 기록).
- 판정 전에 걸러지는 값: MAP 20 미만·200 초과는 기각, 직전 10초 중앙값 대비 30% 넘는 급변은 5초까지 보류(6초째부터 실제 변화로 인정).
- BIS는 SQI 50 미만이거나 BIS 0인데 뇌파가 살아 있으면 위 상태 대신 **센서 점검**으로 빠지고(SENSOR_ALERT), 걸려 있던 BIS 경보는 해제됩니다.
- MAP 55 미만이 누적 10분을 넘으면 회복 뒤에도 남는 별도 빨강 경보(`map_cum`)가 생깁니다.

### 이벤트 종류와 발행·구독 (`core/enums.py` `EventType`)

| 이벤트 | 발행 | 구독 |
|---|---|---|
| `VITAL_UPDATE` | 감시 (매 틱) | 감독 `_on_vital_update` |
| `ALERT` / `ALERT_CLEARED` | 감시 | 감독 `_on_alert` / `_on_alert_cleared` |
| `SENSOR_ALERT` / `SENSOR_CLEARED` | 감시 | 감독 `_on_sensor_alert` / `_on_sensor_cleared` |
| `SUPPRESSION` | 감시 (걸러낸 사건 1건) | — (기록·화면만) |
| `DRUG_SUGGESTION` | 투약 제안 | 감독 `_on_drug_suggestion` |
| `SUGGESTION_CANCELLED` | 감독 (응급 진입 시) | — (기록·화면만) |
| `APPROVAL_RESPONSE` | 감독 `handle_approval` (화면의 승인·반려 → `/api/approve`·`/api/reject`) | 투약 제안·감독 `_on_approval_response` |
| `EMERGENCY` / `EMERGENCY_CLEARED` | 감독 | — (기록·화면만) |
| `PRIORITY_UPDATE` | 감독 (매 틱) | — (기록·화면만) |
| `SYSTEM` | `main.py` (틱 진행·배속·일시정지·구간 이동·리셋) | — (기록·화면만) |
| `ROOM_STATUS` | `main.py` (WebSocket 접속 직후 초기 동기화, 버스를 거치지 않음) | 화면 |
| `APPROVAL_REQUEST`, `RECORD` | 정의만 있고 현재 쓰지 않음 | — |

모든 버스 이벤트는 기록 에이전트(`subscribe_all`)와 대시보드(WebSocket)에도 전달됩니다.

### 설계 원칙
1. **경보 판정은 문헌 근거의 규칙 기반으로 고정합니다.** 판단 과정이 설명 가능해야 하기 때문입니다.
2. **두 층 구조:** 각 수술방 모니터의 즉시 경보(1층)는 그대로 두고, 이 시스템은 그 위에서 여러 방의 순위를 매기는 **보조 계층(2층)** 입니다.
3. **사람이 최종 결정:** 투약은 제안까지만, 승인·처치는 전문의가 합니다.

<a id="why-rules"></a>
### 🤔 왜 규칙 기반 에이전트인가
이 프로젝트의 "에이전트"는 학습 모델이 아니라 **보고 → 판단하고 → 알리는 역할 단위의 파이썬 클래스**입니다 ([`docs/DECISIONS.md`](docs/DECISIONS.md) D-15).

- **자기 상태를 가집니다.** 감시 에이전트는 지표별 지속시간 타이머·최근 10초 기록·센서 문제 상태를, 투약 제안 에이전트는 제안 대기시간과 대기 중 제안을, 감독 에이전트는 4개 방의 종합 상태를 각자 들고 있습니다.
- **스스로 판단합니다.** 같은 1초 데이터를 받아도 각 에이전트가 자기 규칙과 상태로 경보·제안·순위를 정합니다.
- **이벤트 버스로만 대화합니다.** 서로의 함수를 부르지 않고 메시지를 발행·구독하므로, 한 에이전트를 바꾸거나 빼도 나머지는 그대로 동작합니다.

경보 판정에 머신러닝을 쓰지 않은 이유:
1. **설명 가능성** — 모든 경보와 억제 기록에 "MAP 54 < 55" 같은 규칙 문장이 붙어, 의료진이 판단을 바로 검증할 수 있습니다.
2. **재현성** — 같은 입력이면 항상 같은 결과가 나옵니다. CI가 매번 시연 벤치마크를 다시 계산해 저장된 결과와 비교합니다.
3. **안전성** — 기준값이 `config.py` 한 곳에 있고 경계값 테스트로 확인되므로, 학습 데이터에 따라 동작이 바뀌지 않습니다. 사건 라벨도 시연 4건 + 홀드아웃 26건뿐이라 모델을 학습·검증하기에 부족합니다.

AI가 들어갈 자리는 **보조 기능**뿐입니다: 저혈압 예측, 상황 요약 같은 확장 기능이며 경보 판정을 대신하지 않습니다 (D-10·D-15, [제안서](docs/deliverables/01-proposal.md)). 현재 구현에는 없습니다.

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="criteria"></a>
## ⚖️ 판단 기준

모든 기준값은 `config.py`에 모여 있고, 결정 과정은 [`docs/DECISIONS.md`](docs/DECISIONS.md) D-09에 기록되어 있습니다.

### 1. 지표별 경보 기준

> 아래 지속시간은 **2층(전문의용 우선순위)** 에만 적용됩니다. 수술방 안 모니터의 즉시 경보는 그대로 울립니다.

| 지표 | 🟡 주의 | 🔴 위험 | 근거 |
|------|--------|--------|------|
| **MAP↓** | 65 mmHg 미만 **1분 이상** | 55 미만 **즉시** / 55 미만 **누적 10분** 시 회복 후에도 유지되는 위험 경고 | 주의: POQI 합의문 — 비심장 수술에서 MAP 60\~70 미만은 짧아도 해롭다 (Sessler 2019 [[4]](#references), 65는 이 범위 안의 값) · 위험: AlertWatch OR 기본값 — 55 미만 빨강, 55 미만 누적 10분 이상이면 계속 남는 빨강 경고 (Tremper 2018 [[3]](#references)) |
| **MAP↑** | 110 초과 1분 이상 | 130 초과가 **60초 이상** | 팀 설정. 실제 데이터에서 동맥관 세척으로 MAP 140\~237이 수십 초 튀는 것을 확인해 위험 단계에 지연을 둠 |
| **SpO₂** | 90% 미만 **2분 이상** | 85% 이하 **2분 이상** | 마취 기록 95,407건 연구의 저산소증(SpO₂ 90 미만 2분 이상)·심한 저산소증(85 이하 2분 이상) 정의 (Ehrenfeld 2010 [[5]](#references)) |
| **BIS** | 목표 범위 40\~60 이탈 1분 이상 | 이탈 **5분 이상**, 또는 30 미만 즉시 | 40\~60은 마취 유지 중 BIS 권장 범위 (Cochrane 고찰, Punjasawadwong 2014 [[18]](#references)) · 5분·30은 팀 설정 (근거 기록 없음, [한계](#limitations) 참고. 사후 참고 문헌 [[15]](#references)[[16]](#references)[[17]](#references)) |
| **HR** | 50 미만 또는 100 초과, 1분 이상 | 40 미만 또는 120 초과 | 주의: 서맥 50 미만은 ACLS 정의 (OpenAnesthesia [[8]](#references)), 수술 중 최고 HR 100 초과는 수술 후 심근손상과 연관 (VISION, Abbott 2018 [[7]](#references)) · 위험: 팀 설정 |
| **EtCO₂** | 30 미만 또는 45 초과, 1분 이상 | 50 초과 | 정상 35\~45 mmHg. 마취 중 30\~35는 흔히 유지하는 경도 저탄산이라 30 미만부터 경보 (Way & Hill 2011 [[9]](#references), 이 논문은 지금보다 높은 목표값을 제안) · 위험: 팀 설정 |
| **체온** | 36.0°C 미만 또는 38.0°C 초과, 1분 이상 | — | 수술 전후 저체온 = 심부체온 36.0°C 미만 (NICE CG65 [[6]](#references)) · 38.0은 팀 설정 |

대괄호 번호는 아래 [참고문헌](#references) 번호입니다. 표의 각 근거는 2026-12-03에 논문 원문(초록·본문)과 대조해 확인했습니다. '팀 설정'은 출처 기록이 없는 값입니다 ([`docs/DECISIONS.md`](docs/DECISIONS.md) D-09).

**지속시간을 두는 이유:** 기준값만 쓰면 경보의 71.84%가 임상적으로 무관했고, 지연을 두면 진짜 경보 비율이 크게 올라갑니다 (Schmid 2017 [[2]](#references)).

### 2. 가짜 경보 감별 규칙

| 유형 | 판정 규칙 | 처리 |
|------|----------|------|
| **센서 불량 (BIS)** | SQI 50% 미만, 또는 BIS=0인데 δ파 30% 이상·SR 40% 미만으로 뇌파가 살아 있음 | 의료 위험 경보 대신 **🔧 센서 점검**으로 분류 |
| **측정 아티팩트** | MAP 20 미만 또는 200 초과 (생리적으로 불가능) | 즉시 기각 |
| **순간 잡음** | 직전 10초 중앙값 대비 30% 이상 급변 후 5초 안에 복귀 | 기각. 6초 이상 지속되면 실제 변화로 인정 |
| **동맥관 세척** | MAP 위험 수준 상승이 60초 안에 끝남 | 위험 경보 보류, 센서 잡음으로 기록 |
| **일시 이탈** | 주의 범위를 5초 이상 벗어났다가 지속시간 기준 전에 회복 | 경보 보류, 일시 이탈로 기록 |

BIS 센서 불량 감별은 BIS 수치가 근전도·전기 간섭 등으로 잘못 표시될 수 있다는 보고(Bruhn 2000 [[10]](#references) 등)에 근거해, **수치 하나가 아니라 원시 뇌파를 함께 보도록** 설계했습니다.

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

실제 데이터 검증에서 "16분째 저체온 노랑인 방"이 "방금 저혈압이 시작된 방"보다 1위가 되는 문제를 발견해 위급도 비율 방식으로 보정했습니다. 정렬은 단계 → 센서 점검 여부 → 점수 순이고, 모두 같으면 방 번호 순입니다.

### 4. 투약 제안 규칙 (제안만, 승인 필요)
- BIS > 60이 30초 이상 → 프로포폴 +0.5 mcg/mL 제안 / BIS < 40 → −0.5 (센서 불량 시 보류)
- MAP < 65가 30초 이상 → 레미펜타닐 −0.5 ng/mL 감량 고려 제안 (하한 2.0, 수액·승압제 병행은 의사 판단)
- 같은 약물은 제안 후 60초 쿨다운. **응급(빨강) 진입 시 대기 중 제안 자동 취소**

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="related"></a>
## 🔍 기존 연구·유사 프로젝트와의 차이

### 기존 연구·상용 시스템
| 기존 연구·시스템 | 내용 | AI-Addict와의 차이 |
|------------------|------|-------------------|
| **AlertWatch OR** (Tremper et al., *BMC Anesthesiol* 2018) | 여러 데이터를 모아 색·문자로 경보하는 FDA 승인 의사결정 지원 화면 | 환자 **한 명**의 화면 중심 → 우리는 **4개 방을 한 화면에서 위험도 순으로 정렬** |
| **Anesthesiology Control Tower** (WashU, TECTONICS 시험 *Br J Anaesth* 2025 [[11]](#references)) | 수술실 밖 의료진이 원격으로 여러 방을 감시. 71,927건 무작위 시험에서 30일 사망·합병증 개선은 확인되지 않음 | **사람이** 전체를 지켜보는 구조 → 우리는 **에이전트가 먼저 거르고 순위를 정리**해 사람의 부담을 줄임 |
| **Acumen HPI** (Edwards) | 동맥압 파형으로 저혈압을 예측하는 상용 소프트웨어 | 단일 환자·특정 장비 필요 → 우리는 다중 방 통합, **공개 데이터로 누구나 재현 가능** |
| **서울아산병원 저혈압 예측 AI** (*IEEE TNNLS* 2024, 2023 온라인 공개 [[12]](#references)) | 판단 근거를 함께 제시하는 저혈압 예측 모델 | 단일 지표 예측 연구 → 우리는 **여러 지표·여러 방을 묶는 감독 흐름** |
| **적응형 경보 지연** (Schmid et al., *J Clin Monit Comput* 2017) | 기준 이탈 정도에 따라 경보를 지연해 무관한 경보를 줄임 | 단일 환자의 경보 수 감소 → 우리는 지연 규칙에 **센서 감별·우선순위**를 결합하고, **걸러낸 이유를 기록해 보여줌** |

### 유사 공개 프로젝트 (GitHub)
각 저장소의 README를 2026-12-01에 직접 읽고 적었습니다. 목적이 서로 달라 우열 비교가 아니라 **무엇이 다른지**만 정리했습니다.

| 프로젝트 | 그 프로젝트가 하는 일 | AI-Addict가 하는 일 |
|---|---|---|
| [Capno-Labs/capno-core](https://github.com/Capno-Labs/capno-core) | 마취 시뮬레이션 교육용 웹앱. 교수자가 슬라이더로 가상 환자 한 명의 바이탈을 실시간으로 조작하고, 학생은 모니터 화면을 보며 시나리오를 진행한 뒤 디브리핑 | 사람이 값을 조작하지 않고 **실제 수술 기록(VitalDB)을 재생**하며, **여러 방을 에이전트가 자동 감시해 우선순위**를 매김 |
| [fechachris4/Reinforcement_learning_for_Anesthesia](https://github.com/fechachris4/Reinforcement_learning_for_Anesthesia) | 강화학습(SAC)과 PID로 프로포폴을 **자동 투약하는 폐루프** 제어 비교. 지표는 BIS 하나, 환자는 약동학 모델(Eleveld 2018)로 만든 가상 환자 | **자동 투약은 하지 않고** 제안만 한 뒤 사람이 승인. 6개 지표를 보고, 데이터는 **실제 수술 기록** |
| [aryan9-6-5/VitalWatch](https://github.com/aryan9-6-5/VitalWatch) | **퇴원 후** 원격 모니터링. LLM 에이전트가 환자 입력에서 바이탈을 추출·설명하고, ML(XGBoost·LightGBM) 위험 점수가 높으면 의사 이메일·가족 알림·**구급차 호출 티켓을 자동 생성** | **수술 중** 1초 단위 실시간 감시. 경보·억제마다 **규칙 근거를 기록**하고, 자동 조치 없이 **사람이 최종 결정** |

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="safety"></a>
## 🛡 안전·보안 설계

**이 시스템은 의료기기가 아닙니다.** 공개 기록을 재생하는 연구·교육용 시뮬레이션이며, 실제 모니터·펌프 등 장비와 연결되는 출력이 없습니다. 화면 왼쪽 위와 방 상세 창에 '연구·교육용' 표지가 있습니다 (`tests/test_ui_labels.py`).

### 실패 시 안전한 쪽으로 (fail-safe)
| 상황 | 시스템 동작 | 구현 · 테스트 |
|---|---|---|
| BIS 센서 문제 (SQI 50 미만, BIS 0인데 뇌파 정상) | 빨강 의료 경보 대신 **센서 점검** 표시, 걸려 있던 BIS 경보 해제. SQI가 낮으면 프로포폴 제안도 보류 | `agents/room_monitor.py`, `agents/medication.py` · `test_low_sqi_is_sensor_check_not_red`, `test_no_propofol_suggestion_while_sqi_is_low` |
| 응급(빨강) 진입 | 그 방의 **대기 중 투약 제안 자동 취소** | `agents/supervisor.py` `process` · `test_emergency_cancels_pending_suggestion_and_blocks_late_approval` |
| 취소된 제안을 뒤늦게 승인 | **승인 차단** (반영 안 됨) | `agents/supervisor.py` `handle_approval` · 같은 테스트 |
| 승인 전 | 목표 농도 표시값이 바뀌지 않음 | `test_approval_applies_target_only_when_approved`, `test_rejection_keeps_target` |
| 신호 끊김 | 10초까지는 마지막 값을 유지하고, 그보다 오래 새 값이 없으면 `None`으로 바꿔 판정을 건너뜀 (오래된 값으로 경보를 내지 않음) | `replay/replayer.py` `HOLD_S` · `test_missing_values_are_skipped_safely` |
| 한 방 처리 중 오류 | 그 방만 건너뛰고 다른 방은 계속 | `main.py` `_process_single_tick` (방별 예외 격리) |

### 보안
- **보기 전용 모드:** 환경변수 `ADMIN_KEY`가 있으면 리셋·구간 이동·배속·일시정지·승인/반려 API는 같은 키를 가진 요청만 허용하고 나머지는 403입니다. 키 비교는 타이밍 공격을 막는 `hmac.compare_digest`를 씁니다 (`main.py` `is_admin_key` · `tests/test_api_security.py`).
- **정적 파일 경로 조작 방지:** 요청 경로를 실제 경로로 바꾼 뒤 `static/` 안의 파일만 돌려주고, `../`로 밖의 파일(`config.py` 등)을 요청하면 404입니다 (`test_path_traversal_is_blocked`).
- **비밀값:** 관리자 키는 Render 환경변수에만 두고 코드·저장소에 넣지 않습니다 (`render.yaml`, `.gitignore`의 `.env`).

### 개인정보
- 데이터는 서울대학교병원이 공개한 **비식별 데이터셋 VitalDB**입니다 (Lee et al., *Scientific Data* 2022).
- 수술 전체 원본 기록(`cases/`)은 저장소에 넣지 않습니다. 저장소에는 시연용 16분 구간 4건(`demo/`, 약 4MB)만 있습니다.

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="limitations"></a>
## ⚠️ 한계 및 향후 과제

| 한계 | 내용 | 향후 과제 |
|---|---|---|
| 검증 규모 | 시연 4건은 골라 넣은 사례이고, 홀드아웃도 26건(저혈압 4·BIS 6·잡음 16)뿐이라 탐지율을 일반화할 수 없습니다. 저산소증(SpO₂) 사건은 평가하지 못했습니다 | 더 많은 VitalDB 케이스로 사건 유형별 평가 |
| 라벨 한계 | 홀드아웃 라벨(D-06)은 케이스 선정용 엄격한 기준이고 케이스마다 사건 1개만 표시합니다. 시스템 노랑 조건이 라벨보다 느슨해 탐지율은 규칙 동작 확인일 뿐 임상 민감도가 아니고, 라벨 외 경보가 모두 오경보인지도 알 수 없습니다 ([비교 표](#label-limits)) | 판독자 2명 블라인드 판독과 의료진 검토로 독립 라벨 만들기 ([Roadmap](#roadmap)) |
| 홀드아웃 독립성 | 홀드아웃 사건은 시연 케이스를 고를 때 같은 후보 목록(`data/events_shortlist.csv`)에 있었고, 케이스 선정용 그래프(`data/scripts/4_plot_cases.py`, MAP 65·BIS 60 기준선만 표시, 지속시간은 재지 않음)를 눈으로 본 기록이 있습니다. 다만 **홀드아웃 평가는 2026-12-01에 처음 실행했고 그 뒤 판정 기준과 코드(`config.py`, `agents/`, `core/`)는 바뀌지 않았습니다** — 홀드아웃 결과를 보고 기준을 맞춘 적은 없습니다. 기준별 근거: MAP 상승 빨강 60초는 시연 OR-1·OR-3의 동맥관 세척(MAP 140\~237, 20\~50초)을 보고 정했습니다(커밋 `749eaad`, 홀드아웃 데이터를 받기 전). BIS 5분은 근거 기록이 없습니다(D-09에 '팀 결정'만 있음). MAP 130·HR 120/40·BIS 30·체온 38.0은 첫 구현(커밋 `f2b0581`)부터 있던 값으로 출처 기록이 없습니다 (팀 확인 2026-12-03) | 기준을 새로 정하면 그 뒤에 뽑은 케이스로 재평가 |
| 재생 방식 | 실제 장비가 아니라 기록 재생입니다. 실시간 장비 연동, 네트워크 지연, 실제 경보 소리는 다루지 않습니다 | — (범위 밖) |
| 기준의 근거 | MAP 상승 빨강(130·60초), HR·EtCO₂ 위험 기준, BIS 5분·30, 체온 38.0은 문헌이 아니라 팀 설정입니다 (D-09). 특히 BIS 5분은 검증된 경보 기준이 아니라 순위를 매기기 위한 값입니다. 문헌에서 5분은 낮은 BIS·EEG 억제 노출을 나누는 기준으로 쓰였고(Willingham 2014, Yoon 2020), BIS가 5분 구간 중앙값으로 60을 넘을 때 울리는 경보는 수술 중 각성 예측 민감도가 0.09였습니다(Shanks 2015). 이 문헌들은 기준을 정한 뒤 찾은 참고 자료입니다 | 문헌·전문의 검토 |
| 임상 검증 | 의료진 사용성 평가나 임상 검증은 하지 않았습니다 | 전문의 대상 사용성 평가 |
| 노랑 타이머 초기화 | 짧은 정상 복귀도 대기 타이머를 초기화합니다. 시연에서는 V1과 V1+V2의 초기화가 54회에서 30회로 줄고 전체 경보가 11건에서 14건으로 늘었습니다. OR-3·OR-4 탐지 시각은 각각 5:26·9:46으로 같았습니다. 기본 설정은 바꾸지 않았다. | [비교 결과](results/benchmark.md#알려진-한계-비교-실험)를 바탕으로 별도 홀드아웃에서 평가 |
| HR 위험 단계 교체 | 홀드아웃에서 HR 단계 교체가 83회 기록됐습니다. 시연에서 V2 단독의 경보 11건, 빨강 2건, 단계 교체 5회는 기본 조건과 같았습니다. 이 시연 결과만으로 HR 위험 지속 조건의 효과를 판단할 수 없습니다. | HR 위험 구간을 포함한 별도 평가에서 탐지 지연과 단계 교체 비교 |
| 구간 이동 | 구간 이동 시 지속시간 타이머를 새로 시작하므로, 처음부터 재생한 결과와 몇 초 다를 수 있습니다 | 이동 시 처음부터 목표 시각까지 상태 재구성 (상세 설계서 방식) |
| 저장 | 기록·통계는 서버 메모리에만 있어 재시작하면 사라지고, 이벤트 기록은 최근 5,000건만 남깁니다. 서버는 단일 프로세스입니다 | 파일·DB 저장 |
| 파일 누락 | 실제 케이스를 하나라도 못 읽으면 그 방만이 아니라 4개 방 모두 가상 시나리오로 바뀝니다 | 방 단위 오류 표시 |
| 화면 범위 | 대시보드 상세 화면에는 ECG·동맥압 원파형이 없습니다 (재생기 확인 화면 `replay/`에만 있음). 환자 위험도(ASA)는 점수에 넣지 않았습니다 | [`docs/TRACEABILITY.md`](docs/TRACEABILITY.md)의 부분 충족 항목 |

<a id="roadmap"></a>
### 🗺 Roadmap
위 표의 '향후 과제'를 체크리스트로 옮긴 것입니다. 완료 항목은 근거 파일을 함께 적었습니다.

- [x] 시연 4건 벤치마크와 CI 재현 확인 ([`results/benchmark.md`](results/benchmark.md), [`.github/workflows/tests.yml`](.github/workflows/tests.yml))
- [x] 시연에 쓰지 않은 사건 26건 홀드아웃 평가 ([`results/holdout.md`](results/holdout.md))
- [ ] **독립 라벨 검증** — 임상 사건 라벨과 현장 경보 부담을 따로 확인
  1. 홀드아웃 구간을 라벨·시스템 경보를 가린 원자료 추세 그림(MAP·BIS·SQI·HR)으로 만든다
  2. 판독자 2명이 서로 결과를 모르는 상태로(블라인드) 구간마다 '조치가 필요한 이상'의 시작·끝을 표시한다
  3. 두 판독이 다른 구간은 마취통증의학과 전문의가 검토해 확정하고, 판독자 간 일치도(Cohen's κ)를 함께 보고한다
  4. 확정 라벨로 시스템 경보의 양성예측도, 놓친 사건, 지연 시간을 다시 계산한다
  5. 의료진이 4개 방 우선순위 순서가 실제 판단과 맞는지 검토한다
- [ ] 더 많은 VitalDB 케이스로 사건 유형별 평가 (저산소증 포함)
- [ ] 기준을 새로 정하면 그 뒤에 뽑은 케이스로 재평가
- [ ] 팀 설정 기준(MAP 상승 빨강, HR·EtCO₂ 위험, BIS 5분·30, 체온 38.0)의 문헌·전문의 검토
- [ ] 전문의 대상 사용성 평가
- [ ] 노랑 타이머의 짧은 복귀 허용 규칙 검토 (바꾸면 D-09 변경 기록과 재평가)
- [ ] 구간 이동 시 처음부터 목표 시각까지 상태 재구성
- [ ] 기록·통계의 파일·DB 저장
- [ ] 케이스 파일 누락 시 방 단위 오류 표시
- [ ] 상세 화면 원파형·환자 위험도(ASA) ([`docs/TRACEABILITY.md`](docs/TRACEABILITY.md)의 부분 충족 항목)

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="run"></a>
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
- 커버리지 실측: **agents/·core/ 90%** (문장+분기, 테스트 78개, 2026-12-01 `pytest --cov` 측정. 파일별 77\~100%).
- 시험 재현 보고서: `python evaluation/make_test_report.py`가 위 세 명령(`pytest --cov`, `ruff check .`, 벤치마크 `--check`)을 실행해 측정 커밋·시각·OS·Python·패키지 버전·통과/실패 수·파일별 커버리지를 [`results/test-report.md`](results/test-report.md)에 남깁니다 (Python 3.13 실행 결과 커밋).
- 단위 테스트가 확인하는 것: 경보 상태 전이, SpO₂ 2분·BIS 5분·MAP 55 미만 누적 10분 규칙, 동맥관 세척 지연, 잡음·센서 감별, 우선순위 단계 비역전, 응급 시 제안 자동 취소·뒤늦은 승인 차단, 보기 전용 모드(403), 정적 파일 경로 조작 차단, 화면의 연구·교육용 표지, 평가 지표 정의.
- 요구사항별로 어떤 테스트가 확인하는지는 [`docs/TRACEABILITY.md`](docs/TRACEABILITY.md).

### 정량 평가
[성능 평가 결과](#performance)의 명령을 봅니다. 결과 파일 설명은 [`results/README.md`](results/README.md).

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

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="deliverables"></a>
## 📑 단계별 산출물

원본은 `Deliverable/`의 hwp 파일입니다. 지금 파일은 **v1.0.0 기준 개정 검토본(2026-12-03)** 이고, 각 문서 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 문서 첫 장의 상태 칸은 원본 그대로 "공식 승인 미확정"입니다. 구현 착수 전에 쓴 이전 판(v0.2)은 [v1.0.0 태그의 `Deliverable/`](https://github.com/KYU-SW/AI-Addict/tree/v1.0.0/Deliverable)에 남아 있습니다.
요약본은 원본을 줄여 옮기고, 끝에 **저장소와 대조한 결과**(수치·판정이 결과 파일과 같은지, 이전 판과 달라진 점)를 적었습니다.

| 단계 | 문서 | 한 줄 요약 | 요약본 | 원본 |
|---|---|---|---|---|
| 기획 | 01 프로젝트 제안서 | 순간 잡음과 지속 이상을 구분하는 4개 방 연구·교육용 시뮬레이션의 목표·범위, 시연 경보 65 → 11 | [요약](docs/deliverables/01-proposal.md) | [hwp](Deliverable/01%20프로젝트%20제안서.hwp) |
| 기획 | 02 개발 계획서 | 역할(PM·QA·CM·ENG), 개발 단계, Streamlit → FastAPI·WebSocket 전환, 종료 기준 | [요약](docs/deliverables/02-development-plan.md) | [hwp](Deliverable/02%20개발%20계획서.hwp) |
| 관리 | 03 위험관리 계획서 | 위험 R01\~R08(잡음·품질·임상 오인·비밀값·초기 로딩·탐색·로그·BIS 지연)과 대응 | [요약](docs/deliverables/03-risk-management.md) | [hwp](Deliverable/03%20위험관리%20계획서.hwp) |
| 관리 | 04 품질관리 계획서 | 품질 목표, 검증 체계(pytest·ruff·벤치마크·홀드아웃), 수용 시험 T01\~T09 판정 | [요약](docs/deliverables/04-quality-management.md) | [hwp](Deliverable/04%20품질관리%20계획서.hwp) |
| 관리 | 05 형상관리 계획서 | 형상 항목, 이슈 → 브랜치 → PR → CI → 리뷰 → 병합, v1.0.0 기준선 | [요약](docs/deliverables/05-configuration-management.md) | [hwp](Deliverable/05%20형상관리%20계획서.hwp) |
| 요구 | 06 요구사항 분석서 | FR01\~FR07, NFR01\~NFR02와 현재 판정, 요구사항 밖 추가 기능 | [요약](docs/deliverables/06-requirements-analysis.md) | [hwp](Deliverable/06%20요구사항%20분석서.hwp) |
| 요구 | 07 요구사항 심사서 | 충족 3 · 부분 5 · 선택 미구현 1, 보완·승인 조건 (공식 회의록 아님) | [요약](docs/deliverables/07-requirements-review.md) | [hwp](Deliverable/07%20요구사항%20심사서.hwp) |
| 설계 | 08 기본설계서 | 재생기 → 에이전트 → EventBus → 서버 → 화면 구조, 모듈 책임, 안전 설계 | [요약](docs/deliverables/08-basic-design.md) | [hwp](Deliverable/08%20기본설계서.hwp) |
| 설계 | 09 상세 설계서 | 입력 계약, 감시 처리, 순위·제안 상태, 예외 처리와 구간 이동 | [요약](docs/deliverables/09-detailed-design.md) | [hwp](Deliverable/09%20상세%20설계서.hwp) |
| 구현 | 10 구현서 | 파일 구성, 실행·시험 명령, 구현 결과와 제한 | [요약](docs/deliverables/10-implementation.md) | [hwp](Deliverable/10%20구현서.hwp) |
| 시험 | 11 시험 결과서 | 시연 65 → 17 → 11, 홀드아웃 탐지·실패 사례, pytest 78·커버리지 90% | [요약](docs/deliverables/11-test-results.md) | [hwp](Deliverable/11%20시험%20결과서.hwp) |
| 시험 | 12 요구사항 추적 및 검증 보고서 | 요구사항 ↔ 시험 ↔ 구현 위치 ↔ 판정 추적표 | [요약](docs/deliverables/12-traceability-report.md) | [hwp](Deliverable/12%20요구사항%20추적%20및%20검증%20보고서.hwp) |
| 인계 | 13 프로젝트 완료 및 인수 보고서 | 인계 대상, 인수 검토 기준, 잔여 과제 (공식 승인 미확정) | [요약](docs/deliverables/13-completion-acceptance.md) | [hwp](Deliverable/13%20프로젝트%20완료%20및%20인수%20보고서.hwp) |
| 인계 | 14 사용자 및 시연 운영 안내서 | 실행 방법, 시연 순서 OR-1 → OR-4, 문제 해결 | [요약](docs/deliverables/14-user-demo-guide.md) | [hwp](Deliverable/14%20사용자%20및%20시연%20운영%20안내서.hwp) |

요구사항 → 구현 → 테스트 연결: [`docs/TRACEABILITY.md`](docs/TRACEABILITY.md)

기말 발표 자료 (PPT, 2026-12-10): [v1.0.0 릴리스 첨부파일](https://github.com/KYU-SW/AI-Addict/releases/download/v1.0.0/AI-Addict_Final_Presentation_2026-12-10.pptx) · [릴리스 페이지](https://github.com/KYU-SW/AI-Addict/releases/tag/v1.0.0)

<a id="collaboration"></a>
## 🤝 협업 방식
- 브랜치 → 작은 커밋(`type(scope): 한국어 요약`) → PR(양식·`Closes #이슈`) → CI 통과 → 리뷰 1명 이상 승인 → 병합. 자세한 규칙은 [`CONTRIBUTING.md`](CONTRIBUTING.md).
- 경로별 기본 리뷰어: [`.github/CODEOWNERS`](.github/CODEOWNERS) · 이슈·PR 양식: [`.github/`](.github)
- 변경 기록: [`CHANGELOG.md`](CHANGELOG.md) · 설계 결정: [`docs/DECISIONS.md`](docs/DECISIONS.md) · 회의록 양식: [`docs/meetings/TEMPLATE.md`](docs/meetings/TEMPLATE.md)

<a id="ai-tools"></a>
## 🤖 AI 도구 활용
- 일부 구현·테스트·문서 작성에 AI 코딩 도구 **Claude**(Anthropic)를 사용했습니다. 해당 커밋에는 작성자(Claude) 또는 공동 작성자(`Co-Authored-By: Claude`)로 표시되어 있습니다 (수업에서 허용된 범위).
- 작성자가 `Claude`로 표시된 커밋은 김민혁(PM)이 Claude Code로 작업을 지시하고 검토한 것입니다. PR별 내용은 [AI 도구(Claude Code)로 작성한 PR](#ai-prs) 표에 있습니다.
- 경보 기준과 판단 규칙은 팀이 문헌을 근거로 정했고([`docs/DECISIONS.md`](docs/DECISIONS.md) D-09), 테스트와 실제 데이터 평가로 검증했습니다. AI 도구가 만든 수치·인용은 저장소의 실행 결과와 원문으로 확인한 것만 남겼습니다.
- 시스템 자체의 판정에는 AI·머신러닝을 쓰지 않습니다 ([왜 규칙 기반 에이전트인가](#why-rules)).

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="stack"></a>
## 🛠 기술 스택

| 구분 | 기술 |
|------|------|
| 백엔드 | Python, FastAPI, WebSocket, Uvicorn |
| 에이전트 | Python 클래스 + 자체 이벤트 버스 (`core/event_bus.py`) |
| 데이터 | VitalDB, NumPy (서버), Pandas·PyArrow·SciPy (데이터 준비 스크립트) |
| 프론트엔드 | HTML, CSS, 바닐라 JavaScript, Chart.js |
| 품질 | pytest, pytest-cov, ruff, GitHub Actions |
| 배포 | Render (블루프린트 `render.yaml`) |

<a id="structure"></a>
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
│   ├── events_shortlist.csv# 사건 후보 (홀드아웃 평가 대상 포함)
│   └── scripts/            # 케이스 선정·다운로드·시연 구간 생성 (1~7번)
├── demo/                   # 실제 시연 구간 (.npz, 약 4MB)
├── replay/                 # 원본 재생기·확인 화면
├── static/                 # 대시보드 (index.html, style.css, app.js)
├── evaluation/             # 정량 평가 (시연 벤치마크, 홀드아웃, 시험 재현 보고서)
├── results/                # 평가 결과 (자동 생성)
├── docs/
│   ├── DECISIONS.md        # 설계 결정 기록 (기준·근거·시연 구성)
│   ├── TRACEABILITY.md     # 요구사항 → 구현 → 테스트 추적표
│   ├── activities.md       # PM 활동 기록 (날짜·결과물)
│   ├── review-response-2026-12-08.md # AI 채점 지적 대응표
│   ├── deliverables/       # 단계별 산출물 요약본 14종
│   ├── images/             # README 화면 캡처
│   ├── meetings/           # 회의록 (양식 TEMPLATE.md)
│   └── release-v1.0.0.md   # v1.0.0 릴리스 노트
├── Deliverable/            # 단계별 산출물 원본 (hwp)
├── test_*.py               # 기존 검증 스크립트 5종 (python test_xxx.py)
├── tests/                  # pytest 테스트 (스크립트 5종 + 단위 테스트)
├── .github/                # CI·keepalive 워크플로, PR·이슈 양식, CODEOWNERS
├── CONTRIBUTING.md         # 역할·브랜치·커밋·PR·테스트 규칙
├── CHANGELOG.md            # 변경 기록
├── pyproject.toml          # ruff·pytest·coverage 설정
├── LICENSE                 # MIT (코드에만 적용)
├── render.yaml             # 배포 설정
├── requirements.txt        # 전체 (데이터 준비 포함)
├── requirements-dev.txt    # 테스트·린트 도구
└── requirements-server.txt # 서버 구동용 최소
```

<p align="right"><a href="#top">⬆ 맨 위로</a></p>

---

<a id="acknowledgments"></a>
## 🙏 Acknowledgments
- [VitalDB](https://vitaldb.net) — 서울대학교병원이 공개한 수술 중 생체신호 데이터셋 (Lee HC 외, *Sci Data* 2022 [[14]](#references)). 시연·홀드아웃의 모든 수술 기록을 여기서 가져왔습니다.
- [Best-README-Template](https://github.com/othneildrew/Best-README-Template) — 빠른 시작·Roadmap·맨 위로 링크·Acknowledgments 구성을 참고했습니다.
- [Shields.io](https://shields.io) — README 배지.
- [Claude Code](https://claude.com/claude-code) (Anthropic) — 일부 구현·테스트·문서 작업에 사용한 AI 코딩 도구 ([AI 도구 활용](#ai-tools)).

<a id="references"></a>
## 📚 참고문헌

1. Burns ML, Saager L, Cassidy RB, et al. Association of Anesthesiologist Staffing Ratio With Surgical Patient Morbidity and Mortality. *JAMA Surg.* 2022;157(9):807-815. doi:10.1001/jamasurg.2022.2804
2. Schmid F, Goepfert MS, Franz F, et al. Reduction of clinically irrelevant alarms in patient monitoring by adaptive time delays. *J Clin Monit Comput.* 2017;31(1):213-219. doi:10.1007/s10877-015-9808-2
3. Tremper KK, Mace JJ, Gombert JM, et al. Design of a Novel Multifunction Decision Support Display for Anesthesia Care: AlertWatch® OR. *BMC Anesthesiol.* 2018;18:16. doi:10.1186/s12871-018-0478-8
4. Sessler DI, Bloomstone JA, Aronson S, et al. Perioperative Quality Initiative consensus statement on intraoperative blood pressure, risk and outcomes for elective surgery. *Br J Anaesth.* 2019;122(5):563-574. doi:10.1016/j.bja.2019.01.013
5. Ehrenfeld JM, Funk LM, Van Schalkwyk J, et al. The incidence of hypoxemia during surgery: evidence from two institutions. *Can J Anaesth.* 2010;57(10):888-897. doi:10.1007/s12630-010-9366-5
6. National Institute for Health and Care Excellence. Hypothermia: prevention and management in adults having surgery (CG65). 2008, updated 2016. https://www.nice.org.uk/guidance/cg65
7. Abbott TEF, Pearse RM, Archbold RA, et al. A Prospective International Multicentre Cohort Study of Intraoperative Heart Rate and Systolic Blood Pressure and Myocardial Injury After Noncardiac Surgery: Results of the VISION Study. *Anesth Analg.* 2018;126(6):1936-1945. doi:10.1213/ANE.0000000000002560
8. Sullivan K, Lennard L. ACLS: Bradycardia and Tachycardia. OpenAnesthesia. https://www.openanesthesia.org/keywords/acls-bradycardia-and-tachycardia/ (2026-12-03 확인)
9. Way M, Hill GE. Intraoperative End-Tidal Carbon Dioxide Concentrations: What Is the Target? *Anesthesiol Res Pract.* 2011;2011:271539. doi:10.1155/2011/271539
10. Bruhn J, Bouillon TW, Shafer SL. Electromyographic activity falsely elevates the bispectral index. *Anesthesiology.* 2000;92(5):1485-1487. doi:10.1097/00000542-200005000-00042
11. King CR, Fritz BA, Gregory SH, et al. Effect of telemedicine support for intraoperative anaesthesia care on postoperative outcomes: the TECTONICS randomised clinical trial. *Br J Anaesth.* 2025;134(3):671-680. doi:10.1016/j.bja.2024.11.017 (ClinicalTrials.gov NCT03923699)
12. Hwang E, Park YS, Kim JY, Park SH, Kim J, Kim SH. Intraoperative Hypotension Prediction Based on Features Automatically Generated Within an Interpretable Deep Learning Model. *IEEE Trans Neural Netw Learn Syst.* 2024;35(10):13887-13901. doi:10.1109/TNNLS.2023.3273187 (2023-05 온라인 공개, 서울아산병원 마취통증의학과 공동 연구)
13. 보건복지부 (2024.8) — 마취통증의학과 전문의 5,453명 중 종합병원급 이상 1,867명. 원문 제목·링크 미확보, 확인 기록은 `docs/DECISIONS.md` D-13
14. Lee HC 외. VitalDB, a high-fidelity multi-parameter vital signs database in surgical patients. *Sci Data.* 2022;9:279. doi:10.1038/s41597-022-01411-5
15. Willingham M, Ben Abdallah A, Gradwohl S, et al. Association between intraoperative electroencephalographic suppression and postoperative mortality. *Br J Anaesth.* 2014;113(6):1001-1008.
16. Yoon S, Yoo S, Hur M, et al. The cumulative duration of bispectral index less than 40 concurrent with hypotension is associated with 90-day postoperative mortality: a retrospective study. *BMC Anesthesiol.* 2020;20. doi:10.1186/s12871-020-01122-7
17. Shanks AM, Avidan MS, Kheterpal S, et al. Alerting thresholds for the prevention of intraoperative awareness with explicit recall: a secondary analysis of the Michigan Awareness Control Study. *Eur J Anaesthesiol.* 2015;32(5):346-353. doi:10.1097/EJA.0000000000000123
18. Punjasawadwong Y, Phongchiewboon A, Bunchungmongkol N. Bispectral index for improving anaesthetic delivery and postoperative recovery. *Cochrane Database Syst Rev.* 2014;(6):CD003843. doi:10.1002/14651858.CD003843.pub3
19. 중앙일보 (2024.8) — 전공의 이탈 후 수술방 40\~50% 폐쇄, 가장 큰 이유가 마취과 인력 부족이라는 보도 (복지부 설명자료 인용). 원문 제목·링크 미확보, 확인 기록은 `docs/DECISIONS.md` D-13
20. 박민식. 서울아산병원 마취과 의사, 올 들어 5명 사직 왜? 메디게이트뉴스. 2023-07-06. https://medigatenews.com/news/1889622314 (2026-12-09 확인)
21. 건강보험심사평가원 평가운영실 중소병원평가부. 2023년(3차) 마취 적정성 평가결과. 2024.7. 15쪽 [지표1] 마취통증의학과 전문의 1인당 월평균 마취시간, [표 15]. https://www.hira.or.kr/cms/open/04/04/12/2024_14.pdf (2026-12-09 확인)
22. 송수현. [자막뉴스] 14곳 근무한 마취의도 있었다...'프리랜서 마취의' 실태 살펴봤더니. YTN. 2026-06-09 (자료 제공: 더불어민주당 서미화 의원실). https://www.ytn.co.kr/_ln/0134_202606091415068484 (2026-12-09 확인)

<a id="license"></a>
## 📊 데이터 출처 및 라이선스
- VitalDB — 서울대학교병원 공개 수술 중 생체신호 데이터셋 (https://vitaldb.net). 데이터 이용 시 VitalDB 이용 약관을 따릅니다.
- 라이선스: **코드는 MIT**([`LICENSE`](LICENSE)), **VitalDB 데이터(`demo/` 시연 구간 포함)는 VitalDB 이용 약관**을 따릅니다.

<p align="right"><a href="#top">⬆ 맨 위로</a></p>
