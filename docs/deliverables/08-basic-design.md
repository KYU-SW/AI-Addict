# 08 기본설계서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/08 기본설계서.hwp`](../../Deliverable/08%20기본설계서.hwp) (v1.0.0 기준 개정 검토본, 2026-12-03).  
> 원본 첫 장의 상태 칸은 "개정 검토본 / 공식 승인 미확정"이고, 맨 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 내용이 다르면 원본이 우선합니다.  
> 구현 착수 전에 쓴 이전 판(v0.2)은 v1.0.0 태그에 남아 있습니다: [원본 hwp](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/Deliverable/08%20기본설계서.hwp) · [그때의 요약본](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/docs/deliverables/08-basic-design.md)

## 1. 전체 구조

```
VitalDB 기록 → 재생기(1초 단위) → 방별 감시·제안 에이전트 → EventBus → 중앙 감독·기록 → FastAPI/WebSocket → 브라우저
```

| 역할 | 위치 |
|---|---|
| 입력 | `data/real_replayer.py` |
| 처리 | `agents/` |
| 연결 | `core/event_bus.py` |
| 출력 | `main.py`, `static/` |

## 2. 모듈 분리와 책임

| 모듈 | 책임 |
|---|---|
| RoomMonitor | 6개 지표 판정, 잡음 감별 |
| Medication | 승인형 모의 제안 (시뮬레이션) |
| Supervisor | 중앙 순위, 승인 관리 |
| Recorder | 사건과 통계 기록 |

책임을 나눠 시험과 변경 영향 분석을 쉽게 한다.

## 3. 화면과 인터페이스

- 중앙 화면: 4개 방 상태와 위험 순위.
- 상세 화면: 수치, 60초 추세, EEG 대역.
- 일부 원파형: `cases/`가 필요한 별도 재생 화면에서 확인.

## 4. 운영과 안전 설계

- 공개 배포는 보기 전용. 제안을 승인해도 **화면의 시뮬레이션 목표값만** 바뀌고, 실제 장비로 명령을 보내는 경로는 없다.
- 응급 상태가 되면 대기 중인 제안을 취소한다.
- 기록은 메모리에 둔다. 범위는 연구용.

## 저장소와 대조 (2026-12-03)

- 구조는 README '설계' 절의 다이어그램(1틱 처리 순서, 이벤트 발행/구독 표)과 같습니다. 모듈 파일: `agents/room_monitor.py`, `agents/medication.py`, `agents/supervisor.py`, `agents/recorder.py`.
- 응급 시 제안 취소: `tests/test_medication_safety.py`. 시연 16분 동안 제안 15건 중 11건이 응급 진입으로 자동 취소됐습니다 ([`results/benchmark.md`](../../results/benchmark.md)).
- 별도 원파형 화면: `replay/export_viewer.py`, `replay/viewer_template.html`. 전체 기록 `cases/`는 공개 저장소에 대용량 파일을 올리지 않기 위해 넣지 않습니다 ([`docs/DECISIONS.md`](../DECISIONS.md)).
- 원본 끝의 근거 자료: README, `docs/TRACEABILITY.md`, `docs/release-v1.0.0.md`, `results/benchmark.md`, `results/holdout.md`, `CONTRIBUTING.md`, `docs/DECISIONS.md` (모두 저장소에 있음). 원본은 "시험 수치는 기존 기록이며 새로 실행한 결과가 아니다"라고 적었습니다.
