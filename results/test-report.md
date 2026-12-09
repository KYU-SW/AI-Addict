# 시험 재현 보고서

> 자동 생성 파일입니다. 손으로 고치지 않습니다. 다시 만들기: `python evaluation/make_test_report.py`  
> CI(`.github/workflows/tests.yml`)와 같은 세 명령을 실행한 실제 출력입니다.

## 측정 환경

| 항목 | 값 |
|---|---|
| 측정 커밋 | `004d1e3089a553a5d4b8e8840dfba9736e29f6c0` (브랜치 `cm/report-main-snapshot`) |
| 작업 트리 | 커밋과 같음 (추적 파일 변경 없음) |
| 측정 시각 | 2026-12-09 17:54:41 (대한민국 표준시 +0900) |
| OS | Windows-11-10.0.26200-SP0 |
| Python | 3.13.7 (CPython) |

| 패키지 | 버전 |
|---|---|
| pytest | 9.2.0 |
| pytest-cov | 7.1.0 |
| coverage | 7.18.0 |
| ruff | 0.17.6 |
| fastapi | 0.166.0 |
| uvicorn | 0.56.0 |
| numpy | 2.5.5 |
| pandas | 3.1.2 |
| pyarrow | 26.0.1 |
| scipy | 1.18.1 |
| httpx | 0.29.0 |

## 결과 요약

| 단계 | 명령 | 결과 | 시간 |
|---|---|---|---:|
| pytest (커버리지) | `python -m pytest --cov` | ✅ 통과 | 30.7초 |
| ruff | `ruff check .` | ✅ 통과 | 0.3초 |
| 벤치마크 재현 | `python evaluation/run_demo_benchmark.py --check` | ✅ 통과 | 2.5초 |

## pytest

- 전체 82개: 통과 **82**, 실패 0, 오류 0, 건너뜀 0

```text
Name                     Stmts   Miss Branch BrPart  Cover
----------------------------------------------------------
agents\base.py              24      2      0      0    92%
agents\medication.py       174     20     70     11    87%
agents\recorder.py         118     10     38      7    89%
agents\room_monitor.py     340     20    162     14    92%
agents\supervisor.py       211     11     90     18    90%
core\enums.py               33      0      0      0   100%
core\event_bus.py           57     13     12      1    77%
core\models.py             131      6     12      2    94%
----------------------------------------------------------
TOTAL                     1088     82    384     53    90%

2 empty files skipped.
======================= 82 passed, 1 warning in 28.20s ========================
```

### 커버리지 (agents/·core/, 문장+분기, `pyproject.toml` 설정)

| 파일 | 문장 | 놓친 문장 | 분기 | 부분 분기 | 커버리지 |
|---|---:|---:|---:|---:|---:|
| `agents/__init__.py` | 0 | 0 | 0 | 0 | 100% |
| `agents/base.py` | 24 | 2 | 0 | 0 | 92% |
| `agents/medication.py` | 174 | 20 | 70 | 11 | 87% |
| `agents/recorder.py` | 118 | 10 | 38 | 7 | 89% |
| `agents/room_monitor.py` | 340 | 20 | 162 | 14 | 92% |
| `agents/supervisor.py` | 211 | 11 | 90 | 18 | 90% |
| `core/__init__.py` | 0 | 0 | 0 | 0 | 100% |
| `core/enums.py` | 33 | 0 | 0 | 0 | 100% |
| `core/event_bus.py` | 57 | 13 | 12 | 1 | 77% |
| `core/models.py` | 131 | 6 | 12 | 2 | 94% |
| **합계** | 1088 | 82 | 384 | 53 | **90%** |

## ruff

```text
All checks passed!
```

## 시연 벤치마크 재현 확인

`results/benchmark.json`의 결정적 결과(`deterministic`)와 지금 다시 계산한 값을 비교합니다.

```text
재현 확인: 저장된 결과와 같음
```

## 이 보고서가 다루지 않는 것

- 홀드아웃 평가(`evaluation/run_holdout.py`)는 인터넷과 VitalDB 다운로드가 필요해 포함하지 않았습니다. 결과는 `results/holdout.md`(2026-12-01 실행)를 봅니다.
- 이 시험들은 규칙이 설계대로 동작하는지 확인하며, 독립 임상 검증을 대체하지 않습니다.
