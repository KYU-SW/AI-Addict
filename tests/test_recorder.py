"""기록 에이전트 단위 테스트: 모든 이벤트 기록, 경보·제안·응급 통계, 승인율, 내보내기."""

from __future__ import annotations

import asyncio
import json

from agents.medication import MedicationAgent
from agents.recorder import RecorderAgent
from agents.room_monitor import RoomMonitorAgent
from agents.supervisor import SupervisorAgent
from core.enums import EventType
from core.event_bus import EventBus
from core.models import VitalSigns


def run_scenario():
    """한 방에서 저혈압 제안 → 거절, 다시 제안 → 승인, 이후 MAP 55 미만 응급까지 진행."""
    bus = EventBus()
    rm, med = RoomMonitorAgent(1, bus), MedicationAgent(1, bus)
    sup, rec = SupervisorAgent(bus, room_ids=[1, 2, 3, 4]), RecorderAgent(bus)

    async def tick(t, **values):
        v = VitalSigns(room_id=1, timestamp=float(t), **values)
        await rm.process(v)
        await med.process(v, sup.get_room_status(1))
        await sup.process(float(t))

    def pending_ids():
        return [s.id for s in sup.get_room_status(1).pending_suggestions]

    async def run():
        for a in (rm, med, sup, rec):
            await a.start()
        await tick(0, map=80.0, bis=48.0, sqi=90.0, ppf_ct=3.0, rftn_ct=4.0)
        t = 1
        decisions = [False, True]
        while decisions and t < 400:
            await tick(t, map=62.0, bis=48.0, sqi=90.0)
            for sid in pending_ids():
                await sup.handle_approval(sid, decisions.pop(0))
                if not decisions:
                    break
            t += 1
        await tick(t, map=50.0, bis=48.0, sqi=90.0)   # 빨강 → 응급

    asyncio.run(run())
    return rec


def test_summary_counts_and_match_rate():
    rec = run_scenario()
    s = rec.get_summary()
    assert s["total_suggestions"] >= 2
    assert s["approved_suggestions"] == 1 and s["rejected_suggestions"] == 1
    assert rec.get_match_rate() == 0.5 and rec.get_match_rate(1) == 0.5
    assert rec.get_match_rate(2) == 0.0, "제안이 없는 방은 0"
    assert s["yellow_alerts"] >= 1 and s["red_alerts"] >= 1
    assert s["total_emergencies"] == 1 and s["emergencies_by_room"][1] == 1
    assert set(s["alerts_by_room"]) == {1, 2, 3, 4}


def test_timeline_excludes_per_tick_events():
    rec = run_scenario()
    types = {e["event_type"] for e in rec.get_summary()["timeline"]}
    assert EventType.VITAL_UPDATE.value not in types
    assert EventType.PRIORITY_UPDATE.value not in types
    assert {EventType.ALERT.value, EventType.DRUG_SUGGESTION.value,
            EventType.APPROVAL_RESPONSE.value, EventType.EMERGENCY.value} <= types


def test_records_filter_descriptions_and_export():
    rec = run_scenario()
    alerts = rec.get_records(room_id=1, event_type=EventType.ALERT.value, limit=0)
    assert alerts and all("경보]" in r.description for r in alerts)
    assert len(rec.get_records(limit=5)) == 5
    approvals = rec.get_records(event_type=EventType.APPROVAL_RESPONSE.value, limit=0)
    assert any("승인 (반영 완료)" in r.description for r in approvals)
    assert any("거부 (미반영)" in r.description for r in approvals)
    exported = json.loads(rec.export_json())
    assert len(exported) == len(rec.records)
