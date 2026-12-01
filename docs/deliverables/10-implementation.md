# 10 구현서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/10 구현서.hwp`](../../Deliverable/10%20구현서.hwp) (원본 v0.2).  
> 내용이 다르면 원본이 우선합니다. 원본은 재생기만 완성된 시점의 기록이라, 현재 상태는 맨 아래 표를 봅니다.

## 원본의 구현 현황
| 모듈 | 원본 작성 당시 상태 | 인수 시 확인 |
|---|---|---|
| `replay/` | 4개 방 재생기 완료 | 케이스 매핑, 프레임 정합성, D-07 타임라인 |
| HTML 확인 화면 | 완료 | `export_viewer` 출력과 브라우저 표시 |
| `agents/` 방 감시 | 다음 단계 | 품질·지속 이탈·회복 규칙과 근거 |
| `agents/` 중앙 감독 | 예정 | 방 독립성, 결정적 순위, 예외 처리 |
| `dashboard/` 본 화면 | 계획 | 중앙·상세 연결, 같은 스냅샷, 파형 표시 |

## 재생기 실행 절차 (원본, 지금도 동작)
```bash
pip install -r requirements.txt
python data/scripts/6_download_cases.py   # cases/ 에 전체 기록 (케이스당 약 130~195MB)
python -m replay.test_replay              # D-07 대조
python -m replay.export_viewer            # replay/viewer.html 생성 → 브라우저로 열기
```
- `Replayer.tick()`은 재생 시간을 1초 전진시키고 방 ID별 프레임(num·wave)을 돌려준다.

## 운영 점검 순서 (원본)
1. 4개 방이 맞는 케이스로 배정됐는지 확인
2. OR-1 동맥압 튐과 OR-2 품질 이슈 표시 점검
3. OR-3 지속 MAP 이탈 시 경보와 우선순위 기록
4. OR-3 회복 후 OR-4가 우선 대상으로 바뀌는 시각과 원인 기록 (시각은 벽시계가 아니라 재생 틱)

## 장애 진단 (원본)
| 증상 | 확인 |
|---|---|
| 케이스 로딩 실패 | 루트 위치, `cases/` 경로, 매핑 파일, 해시 |
| 원파형 일부 미표시 | 채널 존재, 케이스 시각, 빈 구간, 단위 |
| 탐색 직후 순위 불일치 | 탐색 기준선, 새 스냅샷 틱, 방별 카운터 재구성 |
| 재생 시험과 타임라인 불일치 | 커밋, 시작 위치, 규칙 버전 대조 |

인수 증적 항목: 기준선(커밋·태그·Python·케이스·규칙 버전), 실행(명령·날짜·시작 위치·배속), 결과(시험 ID·틱·방·기대값·판정), 미결(결함 ID·재현 방법·담당).

## 현재 구현 상태 (2026-12-01 저장소 기준)
| 모듈 | 상태 | 위치·확인 방법 |
|---|---|---|
| 재생기 | 완료. 서버는 저장소의 시연 구간(`demo/*.npz`, 약 4MB)을 읽음 | `data/real_replayer.py`, `replay/replayer.py`, `python test_real_replayer.py` |
| 방 감시 에이전트 | 완료 | `agents/room_monitor.py`, `tests/test_room_monitor_rules.py` |
| 투약 제안 에이전트 (원본에 없음) | 완료, 제안만 | `agents/medication.py`, `tests/test_medication_safety.py` |
| 중앙 감독 에이전트 | 완료 | `agents/supervisor.py`, `tests/test_supervisor_priority.py` |
| 기록 에이전트 (원본에 없음) | 완료 | `agents/recorder.py`, `tests/test_recorder.py` |
| 본 화면 | 완료 (`dashboard/`가 아니라 `static/`) | `python main.py` → http://localhost:8000, 화면 예시는 [`docs/images/`](../images/README.md) |
| 시연 타임라인 | 자동 검사 | `python test_demo_clips.py` |
| 정량 평가 | 시연 4건 + 홀드아웃 26건 | `results/benchmark.md`, `results/holdout.md` |

- 서버 실행: `pip install -r requirements-server.txt` → `python main.py`. 전체 테스트: `pytest`.
