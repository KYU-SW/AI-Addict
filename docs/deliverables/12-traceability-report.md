# 12 요구사항 추적 및 검증 보고서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/12 요구사항 추적 및 검증 보고서.hwp`](../../Deliverable/12%20요구사항%20추적%20및%20검증%20보고서.hwp) (v1.0.0 기준 개정 검토본, 2026-12-03).  
> 원본 첫 장의 상태 칸은 "개정 검토본 / 공식 승인 미확정"이고, 맨 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 내용이 다르면 원본이 우선합니다.

## 1. 추적 체계와 판정 규칙

- 요구사항 ID ↔ 시험 ID ↔ 구현 위치 ↔ 결과·잔여 문제를 연결한다.
- 판정 뜻: **충족** = 증적 확인 / **부분** = 제한이 있음 / **미구현** = 선택 기능.
- 원본의 단서: 충족은 현재 문서 증적 기준이며 **공식 인수 승인을 뜻하지 않는다.**

## 2. 추적표 (원본 2·3절)

| 요구사항 | 시험 | 구현 위치 | 판정 |
|---|---|---|---|
| FR01 4개 방 재생 | T01 | `data/real_replayer.py` | 부분 |
| FR02 재생 조작 | T02 | `main.py` | 부분 |
| FR03 신호 판정 | T03\~T05 | `agents/room_monitor.py` | 충족 |
| FR04 품질 보류 | T04 | `agents/room_monitor.py` | 부분 |
| FR05 우선순위 | T06 | `agents/supervisor.py` | 충족 |
| FR06 상세·원파형 | T07 | `static/`, `replay/` | 부분 |
| FR07 (선택) 요약 | T09 | — | 미구현 |
| NFR01 연구용 표시·장비 비연동 | T08 | `main.py`, `static/` | 충족 |
| NFR02 기록·장애 격리 | T01·T02 | `core/event_bus.py`, `agents/recorder.py` | 부분 |

- 합계: 충족 3 (FR03, FR05, NFR01), 부분 5, 선택 미구현 1.
- NFR02가 부분인 이유: 틱 예외 격리는 있으나, 시작 때 파일 문제가 남아 있고 장애를 직접 넣어 보는 시험이 없다.
- 변경 PR에서는 관련 요구사항과 시험(회귀 증적)을 연결한다.

## 저장소와 대조 (2026-12-03)

- 9개 판정이 [`docs/TRACEABILITY.md`](../TRACEABILITY.md)와 모두 같습니다. 함수·테스트 이름 단위의 연결과 부분 충족의 구체적인 차이는 그 문서에 있습니다.
- PR 양식(`.github/PULL_REQUEST_TEMPLATE.md`)에 관련 요구사항·시험을 적는 칸이 있습니다.
- 원본 끝의 근거 자료: README, `docs/TRACEABILITY.md`, `docs/release-v1.0.0.md`, `results/benchmark.md`, `results/holdout.md`, `CONTRIBUTING.md`, `docs/DECISIONS.md` (모두 저장소에 있음). 원본은 "시험 수치는 기존 기록이며 새로 실행한 결과가 아니다"라고 적었습니다.
