# 평가 결과 (results/)

이 폴더의 파일은 모두 스크립트가 자동으로 만든 실측 결과입니다. 손으로 고치지 않습니다.

| 파일 | 만드는 명령 | 데이터 | CI |
|---|---|---|---|
| `benchmark.md`, `benchmark.json` | `python evaluation/run_demo_benchmark.py` | 저장소의 `demo/` 4건 (시연 구간 16분) | 매번 다시 계산해 저장된 값과 같은지 확인 (`--check`) |
| `holdout.md`, `holdout.json` | `python evaluation/run_holdout.py` | VitalDB에서 받은 홀드아웃 사건 (`eval_cache/`, 저장소에 올리지 않음) | 제외 (인터넷·다운로드 필요) |
| `test-report.md` | `python evaluation/make_test_report.py` | pytest(커버리지)·ruff·시연 벤치마크 재현 확인 실행 결과 | CI와 같은 명령을 실행한 기록 (CI가 이 파일을 만들지는 않음) |

- `benchmark.json`의 `deterministic`은 같은 코드·데이터면 항상 같은 값이고, `environment`(처리 시간·메모리)는 실행 컴퓨터마다 다릅니다.
- 홀드아웃 결과가 아직 없으면 `python evaluation/run_holdout.py`를 실행한 사람이 결과 파일을 커밋합니다. 결과가 나빠도 그대로 올립니다.
