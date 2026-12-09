# 10 구현서 — 요약본

> 이 문서는 **요약본**이며 원본은 hwp 파일입니다: [`Deliverable/10 구현서.hwp`](../../Deliverable/10%20구현서.hwp) (v1.0.0 기준 개정 검토본, 2026-12-03).  
> 원본 첫 장의 상태 칸은 "개정 검토본 / 공식 승인 미확정"이고, 맨 끝의 검토·승인 표는 PM·QA·CM·ENG 모두 "검토 완료"로 기입됐습니다(QA 2026-12-03, PM·CM·ENG 2026-12-05). 내용이 다르면 원본이 우선합니다.  
> 구현 착수 전에 쓴 이전 판(v0.2)은 v1.0.0 태그에 남아 있습니다: [원본 hwp](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/Deliverable/10%20구현서.hwp) · [그때의 요약본](https://github.com/KYU-SW/AI-Addict/blob/v1.0.0/docs/deliverables/10-implementation.md)

## 1. 구현 환경과 구성

- Python(FastAPI) 서버 + HTML/CSS/JS 화면 + Chart.js 그래프. 실행 의존성은 `requirements-server.txt`, 시험 의존성은 별도 파일로 관리.
- 주요 파일: `data/real_replayer.py`, `agents/room_monitor.py`, `agents/medication.py`, `agents/supervisor.py`, `agents/recorder.py`, `core/event_bus.py`, `main.py`, `static/`.

## 2. 데이터와 감시 구현

- `data/real_replayer.py`가 기록을 공급하고 `agents/room_monitor.py`가 지표 판정과 센서 감별을 한다.
- 시연 데이터는 `demo/`에 들어 있고, 전체 기록 `cases/`는 따로 관리한다.

## 3. 감독과 기록 구현

- `agents/supervisor.py`: 중앙 순위와 승인 상태 관리.
- `agents/recorder.py`: 사건과 통계 기록.
- `agents/medication.py`: 실제 투약이 아닌 **모의 제안** 기능.

## 4. 실행과 시험 절차

```bash
# 실행 (저장소 루트에서)
pip install -r requirements-server.txt
python main.py            # 브라우저에서 http://localhost:8000

# 시험
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest
python evaluation/run_demo_benchmark.py --check
```

## 5. 구현 결과와 제한

- 구현됨: 4개 방 각 16분 기록 재생, 6개 지표 감시, 센서 점검, 순위, 억제 기록, 감사 통계. 기준선은 v1.0.0.
- 개선 대상: 원파형 접근, 시작 때 로딩 장애 격리, 구간 이동 후 상태. 로그는 메모리에만 있음. 미완료 항목은 추적표 참고.

## 저장소와 대조 (2026-12-03)

- 위 시험 명령 4개를 다시 실행해 모두 통과했습니다 (`pytest` 78 passed, `--check` "저장된 결과와 같음"). CI도 같은 순서로 실행합니다 (`.github/workflows/tests.yml`).
- 원본 끝의 근거 자료: README, `docs/TRACEABILITY.md`, `docs/release-v1.0.0.md`, `results/benchmark.md`, `results/holdout.md`, `CONTRIBUTING.md`, `docs/DECISIONS.md` (모두 저장소에 있음). 원본은 "시험 수치는 기존 기록이며 새로 실행한 결과가 아니다"라고 적었습니다.
