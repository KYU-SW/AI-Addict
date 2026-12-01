"""asyncio 기반 이벤트 버스 — 에이전트 간 통신 허브."""

from __future__ import annotations

import collections
import logging
from typing import Callable, Coroutine, Deque, Dict, List, Optional

from .enums import EventType
from .models import Event

logger = logging.getLogger(__name__)

# 콜백 타입: async def handler(event: Event) -> None
Handler = Callable[[Event], Coroutine]

# 히스토리 최대 보관 수 (config.EVENT_HISTORY_MAXLEN, 없으면 5000). 오래된 이벤트부터 버린다.
DEFAULT_HISTORY_MAXLEN = 5000


def _history_maxlen() -> int:
    try:
        import config  # 저장소 최상위 config.py
        return int(getattr(config, "EVENT_HISTORY_MAXLEN", DEFAULT_HISTORY_MAXLEN))
    except ImportError:
        return DEFAULT_HISTORY_MAXLEN


class EventBus:
    """
    Publish-Subscribe 패턴 이벤트 버스.

    - subscribe(event_type, handler): 특정 이벤트 구독
    - subscribe_all(handler): 모든 이벤트 구독 (기록 에이전트용)
    - publish(event): 이벤트 발행 → 구독자에게 비동기 전달
    - 히스토리는 최근 maxlen건만 보관 (장시간 실행 시 메모리 증가 방지)
    """

    def __init__(self, history_maxlen: Optional[int] = None) -> None:
        self._subscribers: Dict[EventType, List[Handler]] = {}
        self._global_subscribers: List[Handler] = []
        self._history: Deque[Event] = collections.deque(
            maxlen=history_maxlen if history_maxlen is not None else _history_maxlen()
        )
        self._ws_handlers: List[Callable] = []  # WebSocket 브로드캐스트용

    # ── 구독 ──────────────────────────────────────────────────

    def subscribe(self, event_type: EventType, handler: Handler) -> None:
        """특정 EventType에 핸들러 등록."""
        self._subscribers.setdefault(event_type, []).append(handler)

    def subscribe_all(self, handler: Handler) -> None:
        """모든 이벤트를 수신하는 핸들러 등록."""
        self._global_subscribers.append(handler)

    def add_ws_handler(self, handler: Callable) -> None:
        """WebSocket 브로드캐스트 핸들러 등록."""
        self._ws_handlers.append(handler)

    def remove_ws_handler(self, handler: Callable) -> None:
        """WebSocket 핸들러 제거."""
        if handler in self._ws_handlers:
            self._ws_handlers.remove(handler)

    # ── 발행 ──────────────────────────────────────────────────

    async def publish(self, event: Event) -> None:
        """이벤트 발행: 히스토리 저장 → 구독자 호출 → WS 전달."""
        self._history.append(event)

        # 타입별 구독자
        for handler in self._subscribers.get(event.type, []):
            try:
                await handler(event)
            except Exception:
                logger.exception("Handler error for %s", event.type)

        # 글로벌 구독자 (기록 에이전트 등)
        for handler in self._global_subscribers:
            try:
                await handler(event)
            except Exception:
                logger.exception("Global handler error")

        # WebSocket 브로드캐스트
        for ws_handler in list(self._ws_handlers):
            try:
                await ws_handler(event)
            except Exception:
                logger.debug("WS handler removed (disconnected)")
                self.remove_ws_handler(ws_handler)

    # ── 히스토리 조회 ─────────────────────────────────────────

    def get_history(
        self,
        event_type: Optional[EventType] = None,
        room_id: Optional[int] = None,
        limit: int = 100,
    ) -> List[Event]:
        """이벤트 히스토리 필터링 조회 (보관 중인 최근 이벤트 안에서)."""
        result: List[Event] = list(self._history)
        if event_type is not None:
            result = [e for e in result if e.type == event_type]
        if room_id is not None:
            result = [e for e in result if e.data.get("room_id") == room_id]
        return result[-limit:]

    def clear_history(self) -> None:
        """히스토리 초기화."""
        self._history.clear()
