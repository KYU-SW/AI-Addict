"""Regression coverage for the documented limitations and evaluation variants."""

import asyncio

from agents.room_monitor import RoomMonitorAgent
from core.enums import AlertLevel
from core.event_bus import EventBus
from evaluation.variants import LimitationVariant


def test_default_normal_sample_resets_pending_yellow():
    monitor = RoomMonitorAgent(1, EventBus())

    async def run():
        await monitor._handle_alert_state("hr", 110, AlertLevel.YELLOW, 100, "", 0)
        await monitor._handle_alert_state("hr", 90, AlertLevel.GREEN, 100, "", 1)
        assert "hr" not in monitor._yellow_start_times

    asyncio.run(run())


def test_default_hr_red_is_immediate():
    monitor = RoomMonitorAgent(1, EventBus())

    async def run():
        await monitor._handle_alert_state("hr", 130, AlertLevel.RED, 120, "", 0)
        assert monitor.active_alerts["hr"].level == AlertLevel.RED

    asyncio.run(run())


def test_v1_retains_pending_yellow_until_ten_seconds_of_normal_values():
    monitor = LimitationVariant(1, EventBus(), v1=True)

    async def run():
        await monitor._handle_alert_state("hr", 110, AlertLevel.YELLOW, 100, "", 0)
        for tick in range(1, 11):
            await monitor._handle_alert_state("hr", 90, AlertLevel.GREEN, 100, "", tick)
            assert monitor._yellow_start_times["hr"] == 0
        await monitor._handle_alert_state("hr", 90, AlertLevel.GREEN, 100, "", 11)
        assert "hr" not in monitor._yellow_start_times

    asyncio.run(run())


def test_v2_requires_fifteen_seconds_of_continuous_red_hr():
    monitor = LimitationVariant(1, EventBus(), v2=True)

    async def run():
        await monitor._handle_alert_state("hr", 130, AlertLevel.RED, 120, "", 0)
        await monitor._handle_alert_state("hr", 90, AlertLevel.GREEN, 120, "", 1)
        for tick in range(2, 17):
            await monitor._handle_alert_state("hr", 130, AlertLevel.RED, 120, "", tick)
            assert "hr" not in monitor.active_alerts
        await monitor._handle_alert_state("hr", 130, AlertLevel.RED, 120, "", 17)
        assert monitor.active_alerts["hr"].level == AlertLevel.RED

    asyncio.run(run())

