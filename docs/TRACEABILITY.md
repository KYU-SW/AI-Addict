# 요구사항 추적표

[`06 요구사항 분석서`](deliverables/06-requirements-analysis.md)에 **실제로 있는 요구사항만** 적었습니다. 산출물 개정판(v1.0.0 기준, 2026-12-03)의 [`12 요구사항 추적 및 검증 보고서`](deliverables/12-traceability-report.md)와 판정 9개가 같습니다.
각 요구사항이 어디에 구현됐고 어떤 테스트로 확인되는지, 그리고 지금 얼마나 충족하는지를 2026-12-01 저장소 기준으로 정리했습니다.

- 수용 시험 ID(T01~T09)는 [`04 품질관리 계획서`](deliverables/04-quality-management.md)의 것입니다.
- "pytest"로 적은 항목은 `pytest` 한 번으로 모두 실행되고, GitHub Actions가 push·PR마다 돌립니다. 기존 스크립트 5개(`test_*.py`)도 `tests/test_scripts.py`가 함께 실행합니다.
- 충족 표시: ✅ 충족 / 🟡 부분 충족(차이를 적음) / ⬜ 미구현

| 요구사항 | 수용 시험 | 구현 위치 (파일 · 함수) | 검증 (테스트) | 충족 |
|---|---|---|---|---|
| **FR01** 케이스 4건을 OR-1~4에 배정, 1초 단위 프레임 | T01 | `data/selected_cases.csv` · `data/real_replayer.py` `RealCaseReplayer._load_sync`, `get_vitals` · `replay/replayer.py` `CaseReplayer`, `Replayer.tick` | `test_real_replayer.py` (틱 수, 바로가기 시점, 빈칸 → 직전 값, 케이스 끝 → None) · `test_demo_clips.py` (4개 방이 `demo/` 시연 구간을 읽는지) | 🟡 배정·1초 재생은 충족. 한 방 파일이 없으면 **그 방만 오류 표시가 아니라 4개 방 전체가 가상 시나리오로 대체**됨 (`main.py` `lifespan`) |
| **FR02** 일시정지·배속·시작 위치 변경, 같은 데이터 시각에 같은 평가 | T02 | `main.py` `set_speed`, `pause_simulation`, `seek_simulation`, `reset_simulation`, `_clear_transient_agent_states` | `test_timeline.py` (구간 이동 시 대상 틱 1회 처리·화면 초기화 순서, 일시정지 토글, 리셋) · `tests/test_demo_benchmark.py::test_matches_saved_results` 와 CI의 `run_demo_benchmark.py --check` (같은 입력 → 같은 결과) | 🟡 처음부터 재생하면 결과가 항상 같음. **구간 이동 후에는 지속시간 타이머를 새로 시작**하므로 처음부터 재생한 결과와 몇 초 다를 수 있음 (예: OR-4 1위 교체 12:05 → 이동 후 12:06, [`docs/images/README.md`](images/README.md)) |
| **FR03** MAP·HR·SpO₂·BIS·EtCO₂·체온 평가(v0.2 판은 앞의 4개), BIS–SQI 품질 연계, 순간 튐과 지속 이탈 구분 | T03~T05 | `agents/room_monitor.py` `process`, `_evaluate_threshold`, `_handle_alert_state`, `_check_noise_spike` · 기준값 `config.py` (D-09) | `tests/test_room_monitor_rules.py` (상태 전이, 일시 이탈, SpO₂ 2분, BIS 5분, MAP 누적 10분, 동맥관 세척, 불가능 값 기각) · `test_integrity.py` 묶음 2·3 · `test_demo_clips.py` (OR-1 빨강 없음, OR-3 빨강, OR-4 노랑) · [`results/benchmark.md`](../results/benchmark.md), [`results/holdout.md`](../results/holdout.md) | ✅ (EtCO₂·체온까지 6개 지표) |
| **FR04** 품질 문제의 근거·시각 표시, 근거 부족 시 판단 보류 | T04 | `agents/room_monitor.py` `_set_sensor_issue`, `_clear_sensor_issue`, `_record_suppression` · `main.py` `/api/suppressions` · `static/app.js` `renderSuppressionList` | `tests/test_room_monitor_rules.py::test_low_sqi_is_sensor_check_not_red`, `::test_bis_zero_with_suppressed_eeg_is_real_red`, `::test_missing_values_are_skipped_safely` · `test_integrity.py` 묶음 3 · 홀드아웃 잡음 사건 15/16 센서 점검 분류 | 🟡 BIS 품질 문제는 '센서 확인 필요'와 근거·시각으로 표시. **판단 보류는 BIS에만** 있고, 다른 지표는 값이 없으면 판정을 건너뜀(화면에 '보류' 표시는 없음) |
| **FR05** 4개 방 규칙 기반 위험 점수·확인 순위·근거 | T06 | `agents/supervisor.py` `process`, `_alert_score_bonus`, `_param_weight` · `config.py` 우선순위 값 · `static/app.js` `updatePriorityRankings` | `tests/test_supervisor_priority.py` (새 빨강 > 오래된 노랑, 단계 비역전, 급한 지표 우선, 센서 점검 위치, 빨강→노랑 지속시간 유지, 응급 이벤트) · `test_integrity.py` 묶음 1 · `test_demo_clips.py` (OR-3 회복 후 OR-4 1위) | ✅ 동점은 방 번호 순으로 항상 같음 |
| **FR06** 상세 화면: EEG 원파형·대역, ECG, 동맥압, 맥파, 호흡, 추세 | T07 | `static/app.js` `openRoomDetailModal`, `updateRoomDetailModal`, `renderDetailEegChart` · `core/models.py` `VitalSigns._compute_eeg_bands_from_wave` · 원파형: `replay/export_viewer.py`, `replay/viewer_template.html` | `test_real_replayer.py` (2 Hz 사인파 → δ 70% 초과) · 화면은 수동 확인 ([`docs/images/02-room-detail.png`](images/02-room-detail.png)) | 🟡 대시보드 상세는 EEG 3대역·60초 추세·수치. ECG·동맥압·맥파·호흡 **원파형은 재생기 확인 화면에만** 있음(전체 기록 `cases/` 필요) |
| **FR07** (선택) 규칙 결과 요약, 오류 시 감시 계속 | T09 | — | — | ⬜ 구현하지 않음 |
| **NFR01** 연구·시연 표지, 실제 경보·장치·투약·처치 제어 없음 | T08 | `static/index.html` 헤더·상세 창 '연구·교육용' 표지 · `agents/medication.py` `apply_approval`, `agents/supervisor.py` `handle_approval` (승인해야 화면 목표값만 바뀜, 장비 출력 없음) · `main.py` `is_admin_key` (보기 전용 모드) | `tests/test_ui_labels.py` · `tests/test_medication_safety.py` (승인 시에만 반영, 응급 시 대기 제안 취소·뒤늦은 승인 차단) · `tests/test_api_security.py` (관리자 키 없으면 조작 API 403) | ✅ |
| **NFR02** 구성·케이스·프레임 시각 기록, 한 방 장애가 다른 방에 전파되지 않음 | T01·T02 | `data/real_replayer.py` 로드 로그(방·케이스·시작·길이) · `agents/recorder.py` `process` (모든 사건을 재생 시각과 함께 기록) · `main.py` `_process_single_tick` (방별 예외 격리) · `core/event_bus.py` (구독자 오류 격리) | `tests/test_recorder.py` · `tests/test_event_bus.py::test_subscribers_receive_in_order_and_errors_do_not_stop_others` | 🟡 틱 처리 중 한 방의 예외는 격리됨(코드). 이를 직접 주입하는 시험은 없음. 시작 시 파일 누락은 FR01과 같은 한계 |

## 요구사항 밖에서 추가된 것
요구사항 분석서에는 없지만 구현·검증된 기능입니다. 추적표 본문과 섞지 않으려고 따로 적었습니다.

| 기능 | 구현 | 검증 |
|---|---|---|
| 투약 조정 제안 (규칙 기반, 승인 필요) | `agents/medication.py` | `tests/test_medication_safety.py`, `test_integrity.py` 묶음 4 |
| 경보 억제 내역 (걸러낸 이유 기록) | `agents/room_monitor.py` `_record_suppression` | `tests/test_room_monitor_rules.py`, `results/benchmark.md` 3절 |
| 감사 기록·통계 | `agents/recorder.py` | `tests/test_recorder.py` |
| 보기 전용 모드·정적 파일 경로 조작 차단 | `main.py` `is_admin_key`, 정적 파일 경로 | `tests/test_api_security.py` |
| 정량 평가 (원시 기준 대비 경보 감소, 홀드아웃) | `evaluation/` | `tests/test_demo_benchmark.py`, `tests/test_holdout_logic.py`, `tests/test_eval_counting.py` |
