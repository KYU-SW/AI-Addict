"""방별 감시 에이전트의 경보 규칙 단위 테스트 (DECISIONS D-09).

값은 직전 10초 중앙값 대비 30% 미만으로 바꿔 잡음 필터(NOISE_SPIKE_RATIO)에 걸리지 않게 했다.
잡음 필터 자체를 확인하는 테스트만 일부러 30% 넘게 바꾼다.
"""

from __future__ import annotations

import asyncio

import config
from agents.room_monitor import RoomMonitorAgent
from core.enums import AlertLevel, EventType
from core.event_bus import EventBus
from core.models import VitalSigns
from tests.conftest import EventLog, feed


def make_monitor(room_id: int = 1):
    bus = EventBus()
    log = EventLog(bus)
    rm = RoomMonitorAgent(room_id, bus)
    asyncio.run(rm.start())
    return rm, log


# ── 경보 상태 전이 ────────────────────────────────────────────

def test_state_transition_green_wait_yellow_red_downgrade_clear():
    """초록 → 노랑 대기(60초 미만) → 노랑 → 빨강 → 노랑 하향 → 해제."""
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=80.0)                    # 기준선
        await feed(rm, 1, 10, 70, map=62.0)                   # 65 미만 59초 (10~69초)
        assert log.alerts("map") == [], "노랑 조건 60초 전에는 경보 없음"
        assert rm.current_alert_level == AlertLevel.GREEN
        assert "map" in rm._yellow_start_times, "노랑 대기 상태"

        await feed(rm, 1, 70, 71, map=62.0)                   # 60초째
        assert log.alerts("map") == [(70.0, "yellow")]
        assert rm.current_alert_level == AlertLevel.YELLOW

        await feed(rm, 1, 71, 72, map=52.0)                   # 55 미만 → 즉시 빨강
        assert log.alerts("map")[-1] == (71.0, "red")
        assert rm.current_alert_level == AlertLevel.RED

        await feed(rm, 1, 72, 73, map=60.0)                   # 55~65 → 해제 없이 노랑으로 하향
        assert log.alerts("map")[-1] == (72.0, "yellow")
        assert "호전" in rm.active_alerts["map"].message
        assert log.of(EventType.ALERT_CLEARED, "map") == []

        await feed(rm, 1, 73, 74, map=70.0)                   # 65 이상 → 해제
        cleared = log.of(EventType.ALERT_CLEARED, "map")
        assert len(cleared) == 1 and cleared[0].timestamp == 73.0
        assert rm.current_alert_level == AlertLevel.GREEN
        assert rm.suppressed_transients == 0, "경보가 난 사건은 '일시 이탈'로 세지 않음"

    asyncio.run(scenario())


def test_short_excursion_is_suppressed_as_transient():
    """60초 안에 회복된 이탈은 경보 없이 '일시 이탈' 1건으로 기록."""
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=80.0)
        await feed(rm, 1, 10, 40, map=62.0)                   # 30초 이탈
        await feed(rm, 1, 40, 45, map=75.0)                   # 회복
        assert log.alerts("map") == []
        assert rm.suppressed_transients == 1
        kinds = [r["kind"] for r in rm.suppression_log]
        assert kinds == ["transient"]

    asyncio.run(scenario())


# ── 지표별 지속시간 규칙 ─────────────────────────────────────

def test_spo2_yellow_needs_two_minutes():
    """SpO2 90% 미만은 2분(120초) 지속돼야 노랑 (Ehrenfeld 2010)."""
    assert config.YELLOW_PERSISTENCE_SEC["spo2"] == 120
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, spo2=98.0)
        await feed(rm, 1, 10, 130, spo2=88.0)                 # 119초 지속
        assert log.alerts("spo2") == []
        await feed(rm, 1, 130, 131, spo2=88.0)                # 120초째
        assert log.alerts("spo2") == [(130.0, "yellow")]

    asyncio.run(scenario())


def test_spo2_red_needs_two_minutes():
    """SpO2 85% 이하도 2분 지속돼야 빨강. 그 전에는 경보가 나지 않음."""
    assert config.RED_PERSISTENCE_SEC["spo2"] == 120
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, spo2=98.0)
        await feed(rm, 1, 10, 130, spo2=84.0)
        assert log.alerts("spo2") == [], "85% 이하라도 2분 전에는 빨강 아님"
        await feed(rm, 1, 130, 131, spo2=84.0)
        assert log.alerts("spo2") == [(130.0, "red")]

    asyncio.run(scenario())


def test_bis_out_of_range_five_minutes_turns_red():
    """BIS 목표 범위(40~60) 이탈: 1분이면 노랑, 5분(300초) 이어지면 빨강."""
    assert config.BIS_RED_SUSTAIN_SEC == 300
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, bis=50.0, sqi=90.0)
        await feed(rm, 1, 10, 310, bis=64.0, sqi=90.0)        # 10~309초 (300초)
        assert log.alerts("bis") == [(70.0, "yellow")]
        await feed(rm, 1, 310, 311, bis=64.0, sqi=90.0)       # 이탈 300초째
        assert log.alerts("bis")[-1] == (310.0, "red")
        assert "5분 이상 지속" in rm.active_alerts["bis"].message

    asyncio.run(scenario())


def test_map_below_55_cumulative_ten_minutes_keeps_red_after_recovery():
    """MAP 55 미만 누적 10분 → 혈압이 회복돼도 남는 빨강(map_cum) 경고 (AlertWatch OR)."""
    assert config.MAP_CUMULATIVE_RED_SEC == 600
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=70.0)
        await feed(rm, 1, 10, 608, map=52.0)                  # 누적 598초
        assert log.alerts("map_cum") == []
        await feed(rm, 1, 608, 610, map=52.0)                 # 누적 600초 도달
        assert log.alerts("map_cum") == [(609.0, "red")]
        await feed(rm, 1, 610, 615, map=66.0)                 # 혈압 회복
        assert "map" not in rm.active_alerts
        assert "map_cum" in rm.active_alerts
        assert rm.current_alert_level == AlertLevel.RED
        await feed(rm, 1, 615, 700, map=52.0)                 # 다시 떨어져도 누적 경고는 1번만
        assert len(log.alerts("map_cum")) == 1

    asyncio.run(scenario())


# ── 동맥관 세척(플러싱) 지연 ──────────────────────────────────

def test_short_high_map_is_classified_as_flush_without_red():
    """MAP 130 초과가 60초 안에 끝나면 빨강 대신 '동맥관 세척'으로 분류."""
    assert config.MAP_HIGH_RED_DELAY_SEC == 60
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=80.0)
        await feed(rm, 1, 10, 40, map=140.0)                  # 30초 상승
        await feed(rm, 1, 40, 55, map=80.0)                   # 복귀
        assert all(level != "red" for _, level in log.alerts("map"))
        flush = [r for r in rm.suppression_log if r["kind"] == "flush"]
        assert len(flush) == 1 and flush[0]["value"] == 140.0
        assert rm.suppressed_artifacts >= 1

    asyncio.run(scenario())


def test_sustained_high_map_turns_red_after_delay():
    """MAP 130 초과가 60초 넘게 이어지면 빨강."""
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=80.0)
        await feed(rm, 1, 10, 100, map=140.0)
        reds = [t for t, level in log.alerts("map") if level == "red"]
        assert reds, "60초 넘게 이어진 상승은 빨강"
        assert reds[0] - 10 >= 60

    asyncio.run(scenario())


# ── 잡음 필터 ────────────────────────────────────────────────

def test_impossible_map_value_is_rejected_as_artifact():
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=80.0)
        await feed(rm, 1, 10, 13, map=250.0)                  # 200 초과 = 생리적으로 불가능
        await feed(rm, 1, 13, 16, map=80.0)
        assert log.alerts("map") == []
        assert [r["kind"] for r in rm.suppression_log] == ["artifact"]

    asyncio.run(scenario())


# ── BIS 센서 감별 ─────────────────────────────────────────────

def test_low_sqi_is_sensor_check_not_red():
    """SQI 50 미만이면 BIS 값과 관계없이 빨강 대신 '센서 점검'."""
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, bis=50.0, sqi=90.0)
        await feed(rm, 1, 10, 80, bis=0.0, sqi=0.0)
        assert log.alerts("bis") == []
        assert len(log.of(EventType.SENSOR_ALERT, "bis")) == 1
        assert rm.sensor_issues and rm.current_alert_level == AlertLevel.GREEN
        await feed(rm, 1, 80, 85, bis=50.0, sqi=90.0)
        assert len(log.of(EventType.SENSOR_CLEARED, "bis")) == 1
        assert not rm.sensor_issues

    asyncio.run(scenario())


def test_bis_zero_with_suppressed_eeg_is_real_red():
    """BIS 0이어도 SQI 양호·돌발억제(SR) 높음·δ파 없음이면 실제 뇌파 억제 → 빨강."""
    rm, log = make_monitor()

    async def scenario():
        await rm.process(VitalSigns(room_id=1, timestamp=0.0, bis=0.0, sqi=90.0, sr=85.0, eeg_delta=5.0))
        assert log.alerts("bis") == [(0.0, "red")]
        assert not rm.sensor_issues

    asyncio.run(scenario())


def test_missing_values_are_skipped_safely():
    """신호 끊김(None)·NaN은 경보 없이 건너뜀."""
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 30, map=None, spo2=float("nan"), hr=None)
        assert log.alerts() == []
        assert len(log.of(EventType.VITAL_UPDATE)) == 30

    asyncio.run(scenario())


def test_reset_clears_state():
    rm, log = make_monitor()

    async def scenario():
        await feed(rm, 1, 0, 10, map=80.0)
        await feed(rm, 1, 10, 80, map=62.0)
        assert rm.active_alerts
        rm.reset()
        assert not rm.active_alerts and rm.current_alert_level == AlertLevel.GREEN
        assert rm.suppression_log == [] and rm.suppressed_artifacts == 0

    asyncio.run(scenario())
