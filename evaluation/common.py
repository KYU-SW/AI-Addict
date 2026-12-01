"""평가 공통 도구: 재생 데이터를 에이전트 전체(감시·투약 제안·감독·기록)에 통과시키고 결과를 모은다.

run_demo_benchmark.py(#10)와 run_holdout.py(#11)가 함께 쓴다.
- 에이전트 코드는 고치지 않는다. 비교 조건(ablation)은 config 값을 잠시 바꿔서 만든다 (실행 후 원래 값으로 복구).
- '원시 기준'은 에이전트를 쓰지 않고, 같은 경고 기준값을 매초 넘는 순간마다 1회로 센다 (지속시간·잡음 처리 없음).
"""
import asyncio
import contextlib
import sys
import time
from dataclasses import dataclass, field

import config
from agents.medication import MedicationAgent
from agents.recorder import RecorderAgent
from agents.room_monitor import RoomMonitorAgent
from agents.supervisor import SupervisorAgent
from core.enums import EventType
from core.event_bus import EventBus


# 감시 에이전트가 검사하는 6개 지표와 '주의(노랑)' 기준값 (config와 같은 값을 그대로 읽음)
def raw_rules():
    return {
        "map": (config.MAP_WARNING_LOW, config.MAP_WARNING_HIGH),
        "spo2": (config.SPO2_WARNING, None),
        "hr": (config.HR_WARNING_LOW, config.HR_WARNING_HIGH),
        "bis": (config.BIS_TARGET_LOW, config.BIS_TARGET_HIGH),
        "etco2": (config.ETCO2_WARNING_LOW, config.ETCO2_WARNING_HIGH),
        "bt": (config.BT_WARNING_LOW, config.BT_WARNING_HIGH),
    }


# 비교 조건: config 덮어쓰기 묶음. 숫자를 바꿔 해당 기능만 사실상 끄는 방식
OFF_NOISE = {"NOISE_SPIKE_RATIO": 1e9, "MAP_OUTLIER_LOW": -1e9, "MAP_OUTLIER_HIGH": 1e9}
OFF_SENSOR = {"SQI_THRESHOLD": -1.0}
OFF_PERSIST = {"ALERT_PERSISTENCE_SEC": 0, "YELLOW_PERSISTENCE_SEC": {}, "RED_PERSISTENCE_SEC": {},
               "MAP_HIGH_RED_DELAY_SEC": 0}
OFF_FLUSH_DELAY = {"MAP_HIGH_RED_DELAY_SEC": 0}

CONDITIONS = {
    "full": ("전체 시스템", {}),
    "duration_only": ("지속시간 규칙만 (잡음·센서 판별 끔)", {**OFF_NOISE, **OFF_SENSOR, **OFF_FLUSH_DELAY}),
    "no_noise_filter": ("전체 − 순간 잡음 필터", OFF_NOISE),
    "no_sensor_check": ("전체 − SQI 센서 판별", OFF_SENSOR),
    "no_flush_delay": ("전체 − MAP 상승 빨강 60초 지연", OFF_FLUSH_DELAY),
    "no_persistence": ("전체 − 1분 지속 규칙", OFF_PERSIST),
}


@contextlib.contextmanager
def config_overrides(overrides):
    old = {k: getattr(config, k) for k in overrides}
    try:
        for k, v in overrides.items():
            setattr(config, k, v)
        yield
    finally:
        for k, v in old.items():
            setattr(config, k, v)


@dataclass
class RunResult:
    n_ticks: int
    rooms: list
    alerts: list = field(default_factory=list)        # dict(t, room, level, parameter, value, threshold, message)
    sensor_alerts: list = field(default_factory=list)  # dict(t, room, parameter, message)
    suppressions: list = field(default_factory=list)   # 감시 에이전트 suppression_log 기록
    leader: list = field(default_factory=list)         # 틱마다 1위 방 (없으면 None)
    ranking: list = field(default_factory=list)        # 틱마다 [(방, 점수, 단계), ...] 점수 높은 순
    max_level: dict = field(default_factory=dict)
    tick_ms: list = field(default_factory=list)        # 4개 방 전체 1틱 처리 시간 (ms)


def _lv(x):
    return getattr(x, "value", str(x))


async def _run(get_vitals, rooms, n_ticks):
    bus = EventBus()
    mons = {r: RoomMonitorAgent(room_id=r, event_bus=bus) for r in rooms}
    meds = {r: MedicationAgent(room_id=r, event_bus=bus) for r in rooms}
    sup = SupervisorAgent(event_bus=bus, room_ids=list(rooms))
    rec = RecorderAgent(event_bus=bus)
    res = RunResult(n_ticks=n_ticks, rooms=list(rooms), max_level={r: "green" for r in rooms})

    async def on_alert(ev):
        d = ev.data
        res.alerts.append({"t": float(ev.timestamp), "room": d.get("room_id"), "level": _lv(d.get("level")),
                               "parameter": d.get("parameter"), "value": d.get("value"),
                               "threshold": d.get("threshold"), "message": d.get("message", "")})

    async def on_sensor(ev):
        d = ev.data
        res.sensor_alerts.append({"t": float(ev.timestamp), "room": d.get("room_id"),
                                      "parameter": d.get("parameter"), "message": d.get("message", "")})

    bus.subscribe(EventType.ALERT, on_alert)
    bus.subscribe(EventType.SENSOR_ALERT, on_sensor)
    for a in [*mons.values(), *meds.values(), sup, rec]:
        await a.start()

    order = ["green", "yellow", "red"]
    for tick in range(n_ticks):
        t0 = time.perf_counter()
        for r in rooms:
            v = get_vitals(r, tick)
            if v is None:
                continue
            await mons[r].process(v)
            await meds[r].process(v, sup.get_room_status(r))
        await sup.process(float(tick))
        await asyncio.sleep(0)   # 이벤트 버스 구독자 처리
        res.tick_ms.append((time.perf_counter() - t0) * 1000)
        st = {r: sup.get_room_status(r) for r in rooms}
        for r in rooms:
            lv = _lv(st[r].alert_level)
            if lv in order and order.index(lv) > order.index(res.max_level[r]):
                res.max_level[r] = lv
        ranked = sorted(rooms, key=lambda r: -st[r].priority_score)
        res.leader.append(ranked[0] if st[ranked[0]].priority_score > 0 else None)
        res.ranking.append([(r, st[r].priority_score, _lv(st[r].alert_level)) for r in ranked])

    for r in rooms:
        res.suppressions.extend(dict(rec, room=r) for rec in getattr(mons[r], "suppression_log", []))
    return res


def run_agents(get_vitals, rooms, n_ticks, overrides=None):
    """get_vitals(room, tick) → VitalSigns|None 을 n_ticks초 동안 에이전트 전체에 통과."""
    with config_overrides(overrides or {}):
        return asyncio.run(_run(get_vitals, rooms, n_ticks))


def raw_threshold_alarms(get_vitals, rooms, n_ticks):
    """원시 기준: 지표가 '주의' 기준을 벗어나는 순간마다 1회 (지속시간·잡음·센서 판별 없음).

    값이 없는 틱(None)은 상태를 바꾸지 않는다. 반환: dict(t, room, parameter, value) 리스트."""
    rules, out = raw_rules(), []
    for r in rooms:
        prev = {}
        for tick in range(n_ticks):
            v = get_vitals(r, tick)
            if v is None:
                continue
            for k, (lo, hi) in rules.items():
                x = getattr(v, k, None)
                if x is None:
                    continue
                bad = (lo is not None and x < lo) or (hi is not None and x > hi)
                if bad and not prev.get(k):
                    out.append({"t": float(tick), "room": r, "parameter": k, "value": float(x)})
                prev[k] = bad
    return out


def peak_memory_mb():
    try:
        import resource
    except ImportError:
        return None
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024


def pct(a, b):
    return None if not b else round(100.0 * a / b, 1)


def percentile(xs, q):
    if not xs:
        return None
    s = sorted(xs)
    i = min(len(s) - 1, max(0, round(q / 100 * (len(s) - 1))))
    return s[i]


def mmss(t):
    if t is None:
        return "-"
    sign = "-" if t < 0 else ""
    t = abs(round(t))
    return f"{sign}{t // 60}:{t % 60:02d}"
