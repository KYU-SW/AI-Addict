"""평가 스크립트 공통 도구.

- 원본 코드는 고치지 않고 config 값을 잠시 덮어써서 비교 조건(ablation)을 만든다.
- 경보는 '사건(episode)' 단위로 센다: 한 지표가 경보 없음 → 경보 상태가 될 때 1회.
  같은 사건 안의 노랑↔빨강 교체는 새 경보로 세지 않는다 (모든 비교 조건에 같은 정의 적용).
"""

from __future__ import annotations

import contextlib
import math
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

import config
from agents.medication import MedicationAgent
from agents.room_monitor import RoomMonitorAgent
from agents.supervisor import SupervisorAgent
from core.enums import AlertLevel, EventType
from core.event_bus import EventBus
from core.models import Event, VitalSigns

INF = math.inf
PARAMS = ("map", "spo2", "hr", "bis", "etco2", "bt")

# ── 비교 조건 (config 덮어쓰기만 사용) ────────────────────────────
NOISE_FILTER_OFF = {
    "MAP_OUTLIER_LOW": -INF,      # 생리적으로 불가능한 값 기각 끔
    "MAP_OUTLIER_HIGH": INF,
    "NOISE_SPIKE_RATIO": INF,     # 10초 중앙값 대비 30% 급변 보류 끔
}
SENSOR_CHECK_OFF = {
    "SQI_THRESHOLD": -INF,        # SQI 50 미만 → 센서 점검 분류 끔
    "SR_SUPPRESSION_THRESHOLD": -INF,
    "EEG_DELTA_ACTIVITY_MIN": INF,  # BIS 0일 때 δ파로 센서 탈락 감별 끔 → BIS 0은 그대로 빨강
}
FLUSH_DELAY_OFF = {
    "MAP_HIGH_RED_DELAY_SEC": 0,  # MAP 상승 빨강 60초 지연(동맥관 세척 감별) 끔
}

ARMS: Dict[str, Dict[str, object]] = {
    "full": {},
    "duration_only": {**NOISE_FILTER_OFF, **SENSOR_CHECK_OFF, **FLUSH_DELAY_OFF},
    "no_noise_filter": dict(NOISE_FILTER_OFF),
    "no_sensor_check": dict(SENSOR_CHECK_OFF),
    "no_flush_delay": dict(FLUSH_DELAY_OFF),
}
ARM_LABELS = {
    "raw": "① 원시 기준 (임계값만, 지속시간·필터 없음)",
    "duration_only": "② 지속시간 규칙만 (잡음 필터·센서 감별·세척 지연 끔)",
    "full": "③ 전체 시스템",
    "no_noise_filter": "④-a 잡음 필터만 끔",
    "no_sensor_check": "④-b 센서 감별만 끔",
    "no_flush_delay": "④-c 동맥관 세척 지연만 끔",
}


@contextlib.contextmanager
def config_overrides(values: Dict[str, object]) -> Iterator[None]:
    """config 모듈 값을 잠시 바꿨다가 원래대로 되돌림."""
    missing = [k for k in values if not hasattr(config, k)]
    if missing:
        raise KeyError(f"config에 없는 값: {missing}")
    saved = {k: getattr(config, k) for k in values}
    try:
        for k, v in values.items():
            setattr(config, k, v)
        yield
    finally:
        for k, v in saved.items():
            setattr(config, k, v)


def peak_memory_mb() -> Optional[float]:
    """이 프로세스의 최대 메모리(MB). Linux=KB, macOS=바이트 단위, Windows는 측정 생략."""
    try:
        import resource
    except ImportError:
        return None
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024


def level_str(level) -> str:
    return getattr(level, "value", str(level))


# ── 경보 사건 추출 ─────────────────────────────────────────────

@dataclass
class Episode:
    room_id: int
    parameter: str
    start: float
    first_level: str
    reached_red: bool = False
    red_at: Optional[float] = None
    end: Optional[float] = None


@dataclass
class ReplayResult:
    episodes: List[Episode] = field(default_factory=list)
    sensor_alerts: List[Tuple[float, int, str]] = field(default_factory=list)   # (시각, 방, 지표)
    leaders: List[Optional[int]] = field(default_factory=list)                 # 틱별 1위 방 (점수 0이면 None)
    suppression: Dict[int, List[dict]] = field(default_factory=dict)
    suggestions: int = 0
    cancelled: int = 0
    tick_seconds: List[float] = field(default_factory=list)


class EpisodeTracker:
    """ALERT / ALERT_CLEARED 이벤트로 지표별 경보 사건을 만든다."""

    def __init__(self) -> None:
        self.open: Dict[Tuple[int, str], Episode] = {}
        self.episodes: List[Episode] = []

    def on_event(self, e: Event) -> None:
        if e.type == EventType.ALERT:
            key = (int(e.data["room_id"]), str(e.data["parameter"]))
            lvl = level_str(e.data["level"])
            ep = self.open.get(key)
            if ep is None:
                ep = Episode(key[0], key[1], e.timestamp, lvl)
                self.open[key] = ep
                self.episodes.append(ep)
            if lvl == AlertLevel.RED.value and not ep.reached_red:
                ep.reached_red, ep.red_at = True, e.timestamp
        elif e.type == EventType.ALERT_CLEARED:
            key = (int(e.data["room_id"]), str(e.data["parameter"]))
            ep = self.open.pop(key, None)
            if ep is not None:
                ep.end = e.timestamp


def replay_agents(get_vitals: Callable[[int, int], Optional[VitalSigns]], room_ids: Sequence[int],
                  n_ticks: int, overrides: Optional[Dict[str, object]] = None,
                  with_supervisor: bool = True, timed: bool = False) -> ReplayResult:
    """실제 에이전트(감시·투약 제안·감독)에 생체신호를 1초씩 넣고 경보 사건·1위 방을 모은다."""
    import asyncio

    result = ReplayResult()
    tracker = EpisodeTracker()

    async def run() -> None:
        bus = EventBus()
        mons = {r: RoomMonitorAgent(r, bus) for r in room_ids}
        meds = {r: MedicationAgent(r, bus) for r in room_ids}
        sup = SupervisorAgent(bus, room_ids=list(room_ids)) if with_supervisor else None

        async def on_any(e: Event) -> None:
            tracker.on_event(e)
            if e.type == EventType.SENSOR_ALERT:
                result.sensor_alerts.append((e.timestamp, int(e.data["room_id"]), str(e.data["parameter"])))
            elif e.type == EventType.DRUG_SUGGESTION:
                result.suggestions += 1
            elif e.type == EventType.SUGGESTION_CANCELLED:
                result.cancelled += 1
            elif e.type == EventType.PRIORITY_UPDATE:
                top = e.data["rankings"][0] if e.data["rankings"] else None
                result.leaders.append(top["room_id"] if top and top["score"] > 0 else None)

        bus.subscribe_all(on_any)
        for a in (*mons.values(), *meds.values(), *([sup] if sup else [])):
            await a.start()
        for tick in range(n_ticks):
            t0 = time.perf_counter() if timed else 0.0
            for r in room_ids:
                v = get_vitals(r, tick)
                if v is None:
                    continue
                await mons[r].process(v)
                await meds[r].process(v, sup.get_room_status(r) if sup else None)
            if sup:
                await sup.process(float(tick))
            if timed:
                result.tick_seconds.append(time.perf_counter() - t0)
        result.suppression = {r: [dict(x) for x in mons[r].suppression_log] for r in room_ids}

    with config_overrides(overrides or {}):
        asyncio.run(run())
    result.episodes = tracker.episodes
    return result


def raw_baseline(get_vitals: Callable[[int, int], Optional[VitalSigns]], room_ids: Sequence[int],
                 n_ticks: int) -> List[Episode]:
    """① 원시 기준: 같은 임계값으로 매초 판정하고, 정상 → 이상으로 바뀔 때마다 경보 1회.

    지속시간 규칙·잡음 필터·센서 감별·세척 지연을 모두 쓰지 않는다.
    임계값 판정은 감시 에이전트의 _evaluate_threshold를 그대로 쓴다 (센서 감별만 꺼서 BIS 0 = 빨강).
    값이 없는 초(None, 10초 넘게 신호 없음)는 상태를 바꾸지 않는다.
    """
    episodes: List[Episode] = []
    with config_overrides(SENSOR_CHECK_OFF):
        judge = RoomMonitorAgent(0, EventBus())
        for r in room_ids:
            state: Dict[str, Optional[Episode]] = {p: None for p in PARAMS}
            for tick in range(n_ticks):
                v = get_vitals(r, tick)
                if v is None:
                    continue
                for p in PARAMS:
                    val = getattr(v, p)
                    if val is None:
                        continue
                    lvl, _, _ = judge._evaluate_threshold(p, val, v, record_baseline=False)
                    ep = state[p]
                    if lvl == AlertLevel.GREEN:
                        if ep is not None:
                            ep.end = float(tick)
                            state[p] = None
                        continue
                    if ep is None:
                        ep = Episode(r, p, float(tick), lvl.value)
                        episodes.append(ep)
                        state[p] = ep
                    if lvl == AlertLevel.RED and not ep.reached_red:
                        ep.reached_red, ep.red_at = True, float(tick)
    return episodes


# ── 탐지 판정 ─────────────────────────────────────────────────

DETECT_BEFORE_S = 60    # 사건 시작 60초 전부터
DETECT_AFTER_S = 300    # 사건 시작 300초 후까지 나온 경보를 '탐지'로 인정


def first_alarm_in_window(episodes: Sequence[Episode], room_id: int, parameter: str, onset: float,
                          before: float = DETECT_BEFORE_S, after: float = DETECT_AFTER_S) -> Optional[Episode]:
    """사건 시작 −before ~ +after초 안에 시작했거나, 그 구간 시작 시점에 이미 켜져 있던 경보 사건."""
    lo, hi = onset - before, onset + after
    cands = [ep for ep in episodes if ep.room_id == room_id and ep.parameter == parameter
             and ep.start <= hi and (ep.end is None or ep.end >= lo)]
    return min(cands, key=lambda ep: ep.start) if cands else None


def first_sensor_in_window(sensor_alerts: Sequence[Tuple[float, int, str]], room_id: int, parameter: str,
                           onset: float, before: float = DETECT_BEFORE_S,
                           after: float = DETECT_AFTER_S) -> Optional[float]:
    times = [t for t, r, p in sensor_alerts if r == room_id and p == parameter and onset - before <= t <= onset + after]
    return min(times) if times else None


def red_in_window(episodes: Sequence[Episode], room_id: int, parameter: str, lo: float, hi: float) -> bool:
    return any(ep.room_id == room_id and ep.parameter == parameter and ep.reached_red
               and ep.red_at is not None and lo <= ep.red_at <= hi for ep in episodes)


def condition_interval(values: Sequence[Optional[bool]], onset: int, normal_hold: int = 60) -> Tuple[int, int]:
    """사건 진행 구간 [onset, end): onset 이후 조건이 normal_hold초 연속으로 풀린 첫 시점에서 끝.

    values[t] = True(조건 해당) / False(해당 안 함) / None(값 없음 → 연속 판단에서 건너뜀).
    끝까지 풀리지 않으면 데이터 끝까지.
    """
    streak_start, streak = None, 0
    for t in range(onset, len(values)):
        v = values[t]
        if v is None:
            continue
        if v:
            streak_start, streak = None, 0
        else:
            if streak_start is None:
                streak_start = t
            streak += 1
            if streak >= normal_hold:
                return onset, streak_start
    return onset, len(values)


def median(xs: Sequence[float]) -> Optional[float]:
    s = sorted(xs)
    if not s:
        return None
    m = len(s) // 2
    return float(s[m]) if len(s) % 2 else (s[m - 1] + s[m]) / 2.0


def mmss(sec: Optional[float]) -> str:
    if sec is None:
        return "-"
    sign = "-" if sec < 0 else ""
    s = abs(int(round(sec)))
    return f"{sign}{s // 60}:{s % 60:02d}"
