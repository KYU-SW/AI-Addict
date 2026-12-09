"""Evaluation-only variants for the fixed D-16 demo comparison."""

from functools import partial

from agents.room_monitor import RoomMonitorAgent
from core.enums import AlertLevel
from core.event_bus import EventBus

NORMAL_RECOVERY_SECONDS = 10
HR_RED_SECONDS = 15


class LimitationVariant(RoomMonitorAgent):
    def __init__(self, room_id: int, event_bus: EventBus, *, v1: bool = False, v2: bool = False):
        super().__init__(room_id, event_bus)
        self.v1 = v1
        self.v2 = v2
        self.normal_since: dict[str, tuple[float, float]] = {}
        self.hr_red_run: tuple[float, float] | None = None

    def reset(self) -> None:
        super().reset()
        self.normal_since.clear()
        self.hr_red_run = None

    async def _handle_alert_state(
        self, param_name: str, val: float, condition_level: AlertLevel,
        threshold: float, msg: str, timestamp: float,
    ) -> None:
        if self.v2 and param_name == "hr":
            if condition_level == AlertLevel.RED:
                start, previous = self.hr_red_run or (timestamp, timestamp)
                if timestamp - previous > 1:
                    start = timestamp
                self.hr_red_run = (start, timestamp)
                if timestamp - start < HR_RED_SECONDS:
                    condition_level = AlertLevel.YELLOW
            else:
                self.hr_red_run = None

        if (self.v1 and condition_level == AlertLevel.GREEN
                and param_name in self._yellow_start_times and param_name not in self.active_alerts):
            start, previous = self.normal_since.get(param_name, (timestamp, timestamp))
            if timestamp - previous > 1:
                start = timestamp
            self.normal_since[param_name] = (start, timestamp)
            if timestamp - start < NORMAL_RECOVERY_SECONDS:
                # Preserve the pending episode while letting GREEN run the base housekeeping.
                yellow_start = self._yellow_start_times.pop(param_name)
                yellow_info = self._yellow_info.pop(param_name, None)
                await super()._handle_alert_state(param_name, val, condition_level, threshold, msg, timestamp)
                self._yellow_start_times[param_name] = yellow_start
                if yellow_info is not None:
                    self._yellow_info[param_name] = yellow_info
                return

        self.normal_since.pop(param_name, None)
        await super()._handle_alert_state(param_name, val, condition_level, threshold, msg, timestamp)


VARIANTS = {
    "④-d (V1)": partial(LimitationVariant, v1=True),
    "④-e (V2)": partial(LimitationVariant, v2=True),
    "④-f (V1+V2)": partial(LimitationVariant, v1=True, v2=True),
}

