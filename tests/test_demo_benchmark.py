"""시연 벤치마크(evaluation/run_demo_benchmark.py) 테스트.

- 같은 데이터로 다시 계산하면 results/benchmark.json과 같은 결과가 나오는지 (재현성)
- 시스템이 지켜야 할 성질: 전체 시스템 경보 수 ≤ 비교 조건, 센서 문제를 빨강으로 올리지 않음 등
"""

from __future__ import annotations

import json

import pytest

from evaluation import run_demo_benchmark as bench
from tests.conftest import ROOT


@pytest.fixture(scope="module")
def result():
    return bench.compute()


@pytest.mark.slow
def test_matches_saved_results(result):
    saved = json.loads((ROOT / "results" / "benchmark.json").read_text(encoding="utf-8"))
    assert json.loads(json.dumps(result["deterministic"])) == saved["deterministic"], \
        "결과가 달라짐 → python evaluation/run_demo_benchmark.py로 다시 저장하고 변경 이유를 커밋에 적기"


@pytest.mark.slow
def test_full_system_reduces_alarms(result):
    arms = result["deterministic"]["arms"]
    full = arms["full"]["alarms_total"]
    assert full < arms["duration_only"]["alarms_total"] < arms["raw"]["alarms_total"]
    for ablation in ("no_noise_filter", "no_sensor_check", "no_flush_delay"):
        assert full <= arms[ablation]["alarms_total"]


@pytest.mark.slow
def test_key_events_detected_without_false_red(result):
    events = {e["event"]: e for e in result["deterministic"]["key_events"]}
    hypo = events["OR-3 저혈압"]["arms"]["full"]
    assert hypo["detected"] and hypo["first_red_s"] is not None
    bis = events["OR-4 BIS 이탈"]["arms"]["full"]
    assert bis["detected"]
    sensor = events["OR-2 BIS 센서 문제"]["arms"]
    assert sensor["full"]["sensor_classified"] and not sensor["full"]["red_during_event"]
    assert sensor["no_sensor_check"]["red_during_event"], "센서 감별을 끄면 BIS 0이 빨강이 됨 (감별의 효과)"


@pytest.mark.slow
def test_markdown_report_renders(result):
    md = bench.render_markdown(result)
    assert "## 1. 경보 수 비교" in md and "## 2. 핵심 사건 탐지" in md
