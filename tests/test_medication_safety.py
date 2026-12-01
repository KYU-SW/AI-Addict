"""투약 제안 안전장치 단위 테스트: 응급 시 대기 제안 자동 취소, 뒤늦은 승인 차단, 승인 시에만 반영."""

from __future__ import annotations

import asyncio

from agents.medication import MedicationAgent
from agents.room_monitor import RoomMonitorAgent
from agents.supervisor import SupervisorAgent
from core.enums import AlertLevel, DrugType, EventType
from core.event_bus import EventBus
from core.models import VitalSigns
from tests.conftest import EventLog


async def tick(rm, med, sup, t, **values):
    v = VitalSigns(room_id=1, timestamp=float(t), **values)
    await rm.process(v)
    await med.process(v, sup.get_room_status(1))
    await sup.process(float(t))


def setup_room():
    bus = EventBus()
    log = EventLog(bus)
    rm, med = RoomMonitorAgent(1, bus), MedicationAgent(1, bus)
    sup = SupervisorAgent(bus, room_ids=[1])

    async def start():
        for a in (rm, med, sup):
            await a.start()

    asyncio.run(start())
    return bus, log, rm, med, sup


def make_pending_hypotension_suggestion(rm, med, sup):
    """MAP 62(65 미만)를 30초 이상 유지해 레미펜타닐 감량 제안을 하나 만든다."""
    async def run():
        await tick(rm, med, sup, 0, map=80.0, bis=48.0, sqi=90.0, ppf_ct=3.0, rftn_ct=3.0)
        for t in range(1, 40):
            await tick(rm, med, sup, t, map=62.0, bis=48.0, sqi=90.0)

    asyncio.run(run())
    pending = list(sup.get_room_status(1).pending_suggestions)
    assert len(pending) == 1
    assert pending[0].drug_type == DrugType.REMIFENTANIL
    return pending[0]


def test_emergency_cancels_pending_suggestion_and_blocks_late_approval():
    bus, log, rm, med, sup = setup_room()
    sugg = make_pending_hypotension_suggestion(rm, med, sup)

    asyncio.run(tick(rm, med, sup, 40, map=50.0, bis=48.0, sqi=90.0))   # MAP 55 미만 → 빨강·응급
    status = sup.get_room_status(1)
    assert status.alert_level == AlertLevel.RED and status.is_emergency
    cancelled = log.of(EventType.SUGGESTION_CANCELLED)
    assert [e.data["suggestion_id"] for e in cancelled] == [sugg.id]
    assert status.pending_suggestions == []

    before = status.remifentanil_ce
    assert asyncio.run(sup.handle_approval(sugg.id, True)) is None, "취소된 제안의 뒤늦은 승인은 차단"
    assert status.remifentanil_ce == before, "차단된 승인은 목표 농도를 바꾸지 않음"
    assert log.of(EventType.APPROVAL_RESPONSE) == []


def test_approval_applies_target_only_when_approved():
    bus, log, rm, med, sup = setup_room()
    sugg = make_pending_hypotension_suggestion(rm, med, sup)
    status = sup.get_room_status(1)
    assert status.remifentanil_ce == 3.0, "제안만으로는 목표 농도가 바뀌지 않음"

    result = asyncio.run(sup.handle_approval(sugg.id, True))
    assert result is not None and result.approved is True
    assert status.remifentanil_ce == sugg.suggested_value
    assert len(log.of(EventType.APPROVAL_RESPONSE)) == 1


def test_rejection_keeps_target():
    bus, log, rm, med, sup = setup_room()
    sugg = make_pending_hypotension_suggestion(rm, med, sup)
    status = sup.get_room_status(1)

    result = asyncio.run(sup.handle_approval(sugg.id, False))
    assert result is not None and result.approved is False
    assert status.remifentanil_ce == 3.0


def test_unknown_suggestion_returns_none():
    bus, log, rm, med, sup = setup_room()
    assert asyncio.run(sup.handle_approval("없는-id", True)) is None


def test_no_propofol_suggestion_while_sqi_is_low():
    """SQI 50 미만(센서 불량)이면 BIS가 높아도 프로포폴 증량 제안을 내지 않음."""
    bus, log, rm, med, sup = setup_room()

    async def run():
        await tick(rm, med, sup, 0, map=80.0, bis=48.0, sqi=90.0, ppf_ct=3.0, rftn_ct=3.0)
        for t in range(1, 60):
            await tick(rm, med, sup, t, map=80.0, bis=72.0, sqi=30.0)

    asyncio.run(run())
    assert log.of(EventType.DRUG_SUGGESTION) == []
