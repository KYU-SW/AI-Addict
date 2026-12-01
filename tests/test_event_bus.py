"""이벤트 버스 단위 테스트: 구독·발행, 히스토리 상한(deque), 조회 필터."""

from __future__ import annotations

import asyncio

import config
from core.enums import EventType
from core.event_bus import EventBus
from core.models import Event


def ev(t: float, room_id: int = 1, etype: EventType = EventType.SYSTEM) -> Event:
    return Event(type=etype, data={"room_id": room_id, "i": t}, source="test", timestamp=t)


def test_history_is_capped_and_keeps_latest():
    bus = EventBus(history_maxlen=3)

    async def run():
        for i in range(5):
            await bus.publish(ev(float(i)))

    asyncio.run(run())
    assert [e.timestamp for e in bus.get_history()] == [2.0, 3.0, 4.0]


def test_default_cap_comes_from_config():
    assert EventBus()._history.maxlen == config.EVENT_HISTORY_MAXLEN


def test_get_history_filters_and_limit():
    bus = EventBus(history_maxlen=100)

    async def run():
        await bus.publish(ev(1.0, room_id=1, etype=EventType.ALERT))
        await bus.publish(ev(2.0, room_id=2, etype=EventType.ALERT))
        await bus.publish(ev(3.0, room_id=1, etype=EventType.SYSTEM))

    asyncio.run(run())
    assert [e.timestamp for e in bus.get_history(event_type=EventType.ALERT)] == [1.0, 2.0]
    assert [e.timestamp for e in bus.get_history(room_id=1)] == [1.0, 3.0]
    assert [e.timestamp for e in bus.get_history(limit=1)] == [3.0]


def test_subscribers_receive_in_order_and_errors_do_not_stop_others():
    bus = EventBus()
    got = []

    async def bad(e):
        raise RuntimeError("구독자 오류")

    async def good(e):
        got.append(e.timestamp)

    bus.subscribe(EventType.ALERT, bad)
    bus.subscribe(EventType.ALERT, good)

    async def run():
        await bus.publish(ev(1.0, etype=EventType.ALERT))
        await bus.publish(ev(2.0, etype=EventType.SYSTEM))

    asyncio.run(run())
    assert got == [1.0]
