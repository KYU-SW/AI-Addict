# 04 품질관리 계획서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/04 품질관리 계획서.hwp`](../../Deliverable/04%20품질관리%20계획서.hwp) (v1.0.0 기준 개정 검토본, 2026-12-03).  
> 원본 첫 장의 상태 칸은 "개정 검토본 / 공식 승인 미확정"이고, 맨 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 내용이 다르면 원본이 우선합니다.  
> 구현 착수 전에 쓴 이전 판(v0.2)은 v1.0.0 태그에 남아 있습니다: [원본 hwp](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/Deliverable/04%20품질관리%20계획서.hwp) · [그때의 요약본](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/docs/deliverables/04-quality-management.md)

## 1. 품질 목표와 측정

- 품질을 **경보 개수만으로 판단하지 않는다.** 함께 보는 것: 지속 이상 탐지, 센서 점검 분류, 위험 순위 일관성(단계 비역전), 같은 입력의 재현성, 연구용 안전 경계(장비 비연동), 요구사항 추적.

## 2. 검증 체계

| 종류 | 도구 | 목적 |
|---|---|---|
| 단위 시험 | `pytest` | 에이전트와 이벤트 처리 |
| 정적 검사 | `ruff` | 코드 규칙 |
| 회귀 | `run_demo_benchmark.py --check` | 시연 결과가 저장된 값과 같은지 |
| 별도 평가 | 홀드아웃 | 시연에 쓰지 않은 사건 (목적이 다른 증적) |

수용 시험과 현재 판정 (부분·미구현은 이 문서 3절, 충족은 [12 추적 보고서](12-traceability-report.md) 기준):

| 시험 | 내용 | 판정 |
|---|---|---|
| T01 | 데이터 배정·격리 | 부분 |
| T02 | 재생 조작 | 부분 |
| T03 | 순간 튐 | 충족 |
| T04 | 센서 품질 | 부분 |
| T05 | 지속 위험 | 충족 |
| T06 | 순위 | 충족 |
| T07 | 상세 화면 | 부분 |
| T08 | 연구용 경계 | 충족 |
| T09 | (선택) 요약 | 미구현 |

## 3. 품질 게이트와 개선

- 2026-12-01 기록: pytest 78개 통과, `agents/`·`core/` 커버리지 90%. 원본은 이것이 **전체 시스템 무결함을 뜻하지 않는다**고 적었다.
- 부분 충족 항목은 새 회귀 시험과 연결하고, 실제 CI 실행 링크는 승인할 때 확인한다. 승인은 아직 미확정.

## 저장소와 대조 (2026-12-03)

- 요약본을 쓰면서 다시 실행했습니다 (Linux, Python 3.13): `ruff check .` 통과, `pytest` **78 passed**, 커버리지(`agents/`·`core/`, 분기 포함) **90%**, `run_demo_benchmark.py --check` "재현 확인: 저장된 결과와 같음". 원본 수치와 같습니다.
- 같은 검사를 GitHub Actions(`.github/workflows/tests.yml`)가 push·PR마다 돌립니다.
- 원본 끝의 근거 자료: README, `docs/TRACEABILITY.md`, `docs/release-v1.0.0.md`, `results/benchmark.md`, `results/holdout.md`, `CONTRIBUTING.md`, `docs/DECISIONS.md` (모두 저장소에 있음). 원본은 "시험 수치는 기존 기록이며 새로 실행한 결과가 아니다"라고 적었습니다.
