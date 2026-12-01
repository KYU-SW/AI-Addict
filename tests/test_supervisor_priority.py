"""감독 에이전트의 다중 방 우선순위 단위 테스트.

핵심 규칙: 단계(빨강 > 노랑 > 센서 점검 > 초록)는 점수와 관계없이 절대 뒤집히지 않는다 (단계 비역전).
"""

from __future__ import annotations

import asyncio

import config
from agents.supervisor import SupervisorAgent
from core.enums import AlertLevel, EventType
from core.event_bus import EventBus
from core.models import Alert, Event
from tests.conftest import EventLog


async def send_alert(bus: EventBus, room_id: int, parameter: str, level: AlertLevel, t: float) -> None:
    alert = Alert(room_id=room_id, level=level, parameter=parameter, value=0.0, threshold=0.0,
                  message=f"{parameter} {level.value}", timestamp=t)
    await bus.publish(Event(type=EventType.ALERT, data=alert.model_dump(), source="test", timestamp=t))


async def send_sensor(bus: EventBus, room_id: int, t: float) -> None:
    await bus.publish(Event(type=EventType.SENSOR_ALERT,
                            data={"room_id": room_id, "parameter": "bis", "message": "센서 확인 필요", "timestamp": t},
                            source="test", timestamp=t))


def make_supervisor():
    bus = EventBus()
    log = EventLog(bus)
    sup = SupervisorAgent(bus, room_ids=[1, 2, 3, 4])
    asyncio.run(sup.start())
    return bus, sup, log


def last_ranking(log: EventLog):
    return log.of(EventType.PRIORITY_UPDATE)[-1].data["ranking"]


def test_new_red_outranks_long_yellow():
    """60분 지속된 가장 급한 노랑(SpO2)도 방금 생긴 가장 덜 급한 빨강(HR)을 앞서지 못함."""
    bus, sup, log = make_supervisor()

    async def scenario():
        await send_alert(bus, 1, "spo2", AlertLevel.YELLOW, 0.0)
        await sup.process(0.0)
        await sup.process(3600.0)
        await send_alert(bus, 2, "hr", AlertLevel.RED, 3600.0)
        await sup.process(3600.0)

    asyncio.run(scenario())
    s1, s2 = sup.get_room_status(1), sup.get_room_status(2)
    assert s2.priority_score > s1.priority_score
    assert last_ranking(log)[:2] == [2, 1]


def test_tier_scores_cannot_overlap():
    """점수 상한으로도 단계가 겹치지 않음: 노랑 최고점 < 빨강 최저점."""
    max_weight = max(config.PRIORITY_PARAM_WEIGHTS.values())
    min_weight = min(config.PRIORITY_PARAM_WEIGHTS.values())
    yellow_max = (config.PRIORITY_BASE_YELLOW + max_weight + config.PRIORITY_DURATION_MAX_BONUS
                  + config.PRIORITY_W_TREND + 5.0)               # +5 = 센서 점검 보너스
    red_min = config.PRIORITY_BASE_RED + min_weight - config.PRIORITY_W_TREND
    assert yellow_max < red_min


def test_urgent_parameter_outranks_long_low_urgency_yellow():
    """30분 지속된 체온 노랑은 방금 생긴 MAP 노랑보다 뒤 (위급도 가중치)."""
    bus, sup, log = make_supervisor()

    async def scenario():
        await send_alert(bus, 3, "bt", AlertLevel.YELLOW, 0.0)
        await sup.process(0.0)
        await sup.process(1800.0)
        await send_alert(bus, 4, "map", AlertLevel.YELLOW, 1800.0)
        await sup.process(1800.0)
        await sup.process(1801.0)   # 추세 보너스(+5)가 빠진 다음 틱에서도 유지

    asyncio.run(scenario())
    assert last_ranking(log)[:2] == [4, 3]


def test_sensor_check_ranks_between_yellow_and_green():
    bus, sup, log = make_supervisor()

    async def scenario():
        await send_alert(bus, 1, "bt", AlertLevel.YELLOW, 0.0)
        await send_sensor(bus, 2, 0.0)
        await sup.process(0.0)

    asyncio.run(scenario())
    ranking = last_ranking(log)
    assert ranking[0] == 1 and ranking[1] == 2
    assert sup.get_room_status(2).sensor_problem is True


def test_red_to_yellow_downgrade_keeps_duration():
    """같은 지표의 빨강→노랑 교체 중에는 지속시간이 이어짐."""
    bus, sup, _ = make_supervisor()

    async def scenario():
        await send_alert(bus, 1, "map", AlertLevel.RED, 0.0)
        await sup.process(0.0)
        await send_alert(bus, 1, "map", AlertLevel.YELLOW, 300.0)
        await sup.process(300.0)

    asyncio.run(scenario())
    assert sup._param_start_times[(1, "map")] == 0.0


def test_emergency_and_clear_events():
    bus, sup, log = make_supervisor()

    async def scenario():
        await send_alert(bus, 1, "map", AlertLevel.RED, 0.0)
        await sup.process(0.0)
        await bus.publish(Event(type=EventType.ALERT_CLEARED,
                                data={"room_id": 1, "parameter": "map", "alert_id": "x", "timestamp": 10.0},
                                source="test", timestamp=10.0))
        await sup.process(10.0)

    asyncio.run(scenario())
    assert len(log.of(EventType.EMERGENCY)) == 1
    assert len(log.of(EventType.EMERGENCY_CLEARED)) == 1
    assert sup.get_room_status(1).alert_level == AlertLevel.GREEN
