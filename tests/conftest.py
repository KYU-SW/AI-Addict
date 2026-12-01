"""pytest 공통 설정.

- 저장소 최상위를 import 경로와 작업 폴더로 맞춤 (config·data/·demo/를 상대 경로로 읽기 때문)
- 에이전트 테스트용 작은 도우미: 이벤트 기록기, 1초 단위 생체신호 주입
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from core.enums import EventType  # noqa: E402
from core.event_bus import EventBus  # noqa: E402
from core.models import Event, VitalSigns  # noqa: E402


class EventLog:
    """버스의 모든 이벤트를 순서대로 모아 두는 기록기."""

    def __init__(self, bus: EventBus) -> None:
        self.events: List[Event] = []
        bus.subscribe_all(self._on_event)

    async def _on_event(self, event: Event) -> None:
        self.events.append(event)

    def of(self, event_type: EventType, parameter: Optional[str] = None) -> List[Event]:
        out = [e for e in self.events if e.type == event_type]
        if parameter is not None:
            out = [e for e in out if e.data.get("parameter") == parameter]
        return out

    def alerts(self, parameter: Optional[str] = None) -> List[tuple]:
        """(시각, 단계) 목록. 단계는 'yellow'/'red' 문자열."""
        return [(e.timestamp, getattr(e.data["level"], "value", e.data["level"]))
                for e in self.of(EventType.ALERT, parameter)]


async def feed(agent, room_id: int, start: int, end: int, **values) -> None:
    """start초부터 end-1초까지 같은 값을 1초마다 감시 에이전트에 넣음."""
    for t in range(start, end):
        await agent.process(VitalSigns(room_id=room_id, timestamp=float(t), **values))
