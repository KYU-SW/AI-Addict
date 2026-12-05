# 09 상세 설계서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/09 상세 설계서.hwp`](../../Deliverable/09%20상세%20설계서.hwp) (v1.0.0 기준 개정 검토본, 2026-12-03).  
> 원본 첫 장의 상태 칸은 "개정 검토본 / 공식 승인 미확정"이고, 맨 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 내용이 다르면 원본이 우선합니다.  
> 구현 착수 전에 쓴 이전 판(v0.2)은 v1.0.0 태그에 남아 있습니다: [원본 hwp](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/Deliverable/09%20상세%20설계서.hwp) · [그때의 요약본](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/docs/deliverables/09-detailed-design.md)

## 1. 데이터 구조와 입력 계약

- 재생기가 방(OR-1\~OR-4)별 기록을 1초 단위로 전달한다. 6개 생체지표와 BIS 품질(SQI), EEG 대역 정보를 판정에 쓴다.
- 자료형: `core/models.py`의 `VitalSigns`, `Event`, `Alert`, `RoomStatus`. EventBus가 발행과 구독을 중개한다.
- 누락값은 정상값으로 해석하지 않는다. 단, BIS 외 지표의 누락은 판정을 건너뛰는 현재 한계가 있다.

## 2. 이벤트와 감시 처리

- 흐름: 재생 프레임 → 품질 검사 → 지속시간 규칙 판정 → 상태·이벤트 출력. 걸러 낸 경보는 억제 근거로 기록한다.
- 구체적인 임상 임계값은 **이 문서에서 새로 정하지 않는다** (기준값은 `config.py`, 근거는 [`docs/DECISIONS.md`](../DECISIONS.md) D-09).

## 3. 중앙 순위와 제안 상태

- 위험 단계가 다른 경보끼리는 순위가 뒤집히지 않게 점수를 구성한다. 동점이면 방 번호 순.
- 모의 제안 상태: 대기 → 승인, 또는 응급 상황에서 취소.

## 4. 서버와 화면 동기화

- `main.py`(FastAPI + WebSocket)가 브라우저에 상태를 보낸다. `static/`은 Chart.js 추세 화면(상세 60초)과 중앙 목록을 분리한다. 공개 배포에서는 제어 기능을 제한한다(보기 전용).

## 5. 예외 처리와 재생 탐색

| 상황 | 현재 동작 |
|---|---|
| 방별 틱 예외, 이벤트 구독자 오류 | 격리 (다른 방·구독자에 번지지 않음) |
| 시작 때 파일 누락 | 4개 방 전체를 가상 재생으로 대체 |
| 구간 이동(탐색) | 순간 상태와 타이머 초기화 → 연속 재생과 같은 판정 시각을 보장하지 않음 |
| 로그 | 메모리 |

## 6. 설계 검증과 개선

- FR04(품질 보류)와 FR06(원파형)은 부분 충족. 관련 시험은 T02·T04·T07.
- 상태 재구성이나 누락 표시를 고치면 기존 시연 벤치마크와 홀드아웃 지표를 다시 비교한다.

## 저장소와 대조 (2026-12-03)

- 자료형 4개는 `core/models.py`에 있습니다. 누락값 건너뛰기: `tests/test_room_monitor_rules.py::test_missing_values_are_skipped_safely`. 구독자 오류 격리: `tests/test_event_bus.py`.
- 구간 이동 후 판정 시각 차이 예: OR-4 1위 교체가 처음부터 재생하면 12:05, 이동 후에는 12:06 ([`docs/images/README.md`](../images/README.md)).
- 상태 전이와 순위 계산의 세부 그림은 README '설계' 절에 있습니다.
- 원본 끝의 근거 자료: README, `docs/TRACEABILITY.md`, `docs/release-v1.0.0.md`, `results/benchmark.md`, `results/holdout.md`, `CONTRIBUTING.md`, `docs/DECISIONS.md` (모두 저장소에 있음). 원본은 "시험 수치는 기존 기록이며 새로 실행한 결과가 아니다"라고 적었습니다.
