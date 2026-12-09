"""시연 데이터 벤치마크: 저장소의 demo/ 4건(실제 VitalDB 시연 구간 16분)으로 경보 감소와 탐지를 측정.

실행 (저장소 최상위에서, 인터넷·cases/ 불필요):
    python evaluation/run_demo_benchmark.py            → results/benchmark.json, results/benchmark.md 저장
    python evaluation/run_demo_benchmark.py --check    → 다시 계산해 저장된 결과와 같은지 확인 (CI용)

비교 조건 (원본 코드는 고치지 않고 config 값만 덮어씀, evaluation/common.py 참고):
    ① 원시 기준: 같은 임계값, 지속시간·잡음 필터·센서 감별 없이 정상→이상 전환마다 경보 1회
    ② 지속시간 규칙만: 지속시간 규칙은 그대로, 잡음 필터·센서 감별·동맥관 세척 지연을 끔
    ③ 전체 시스템
    ④ ablation: 잡음 필터만 끔 / 센서 감별만 끔 / 동맥관 세척 지연만 끔

주의: 4건은 시연용으로 고른 사례라 일반화 근거가 아니다. 일반 성능은 evaluation/run_holdout.py로 따로 본다.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from data.real_replayer import RealCaseReplayer  # noqa: E402
from evaluation.common import (  # noqa: E402
    ARM_LABELS, ARMS, PARAMS, condition_interval, first_alarm_in_window, first_sensor_in_window,
    mmss, peak_memory_mb, raw_baseline, red_in_window, replay_agents, resets_between,
)

from evaluation.variants import VARIANTS  # noqa: E402

SHORT_RETURN_S = 10   # 정상 범위에 이 시간(초) 이하만 머물렀다가 다시 벗어난 타이머 초기화를 '짧은 복귀'로 셈

ROOM_NAMES = {1: "OR-1", 2: "OR-2", 3: "OR-3", 4: "OR-4"}
RESULTS_DIR = ROOT / "results"
SUPPRESSION_KINDS = {
    "artifact": "순간 잡음 (불가능 값·급변 후 5초 내 복귀)",
    "sensor_fault": "센서 문제 (SQI 50 미만·BIS 0 센서 탈락)",
    "flush": "동맥관 세척 (MAP 상승 60초 내 복귀)",
    "transient": "일시 이탈 (지속시간 기준 미달)",
}

# 핵심 사건 3개: (이름, 방, 판정 지표, 종류). 사건 시작 = selected_cases.csv의 event_onset_s − demo_start_s
KEY_EVENTS = [
    ("OR-3 저혈압", 3, "map", "alarm"),
    ("OR-4 BIS 이탈", 4, "bis", "alarm"),
    ("OR-2 BIS 센서 문제", 2, "bis", "sensor"),
]


def event_condition(name: str, v) -> object:
    """사건 진행 구간 계산용 조건 (D-09 기준값). None = 값 없음."""
    if v is None:
        return None
    if name == "OR-3 저혈압":
        return None if v.map is None else v.map < config.MAP_WARNING_LOW
    if name == "OR-4 BIS 이탈":
        if v.bis is None or (v.sqi is not None and v.sqi < config.SQI_THRESHOLD):
            return None
        return not (config.BIS_TARGET_LOW <= v.bis <= config.BIS_TARGET_HIGH)
    if name == "OR-2 BIS 센서 문제":
        if v.sqi is None and v.bis is None:
            return None
        return (v.sqi is not None and v.sqi < config.SQI_THRESHOLD) or v.bis == 0.0
    raise KeyError(name)


def load_onsets() -> dict:
    with open(ROOT / config.SELECTED_CASES_CSV, encoding="utf-8") as f:
        rows = {r["room"]: r for r in csv.DictReader(f)}
    return {rid: float(rows[name]["event_onset_s"]) - float(rows[name]["demo_start_s"])
            for rid, name in ROOM_NAMES.items()}


def count_by_room_param(episodes) -> dict:
    out = {ROOM_NAMES[r]: {p: 0 for p in (*PARAMS, "map_cum")} for r in ROOM_NAMES}
    for ep in episodes:
        out[ROOM_NAMES[ep.room_id]][ep.parameter] = out[ROOM_NAMES[ep.room_id]].get(ep.parameter, 0) + 1
    return out


def summarize_arm(episodes, sensor_alerts=None, alert_events=None) -> dict:
    changes = {}
    for ep in episodes:
        if ep.level_changes:
            key = f"{ROOM_NAMES[ep.room_id]} {ep.parameter}"
            changes[key] = changes.get(key, 0) + ep.level_changes
    return {
        "alarms_total": len(episodes),
        "red_alarms": sum(1 for ep in episodes if ep.reached_red),
        "sensor_check_notices": len(sensor_alerts or []),
        "level_changes": sum(ep.level_changes for ep in episodes),
        "level_changes_by_room_param": dict(sorted(changes.items())),
        "alert_events": alert_events,
        "by_room_param": count_by_room_param(episodes),
    }


def summarize_resets(resets) -> dict:
    """노랑 타이머 초기화를 방·지표별로 센다 (전체 횟수, 짧은 복귀, 센서 점검으로 멈춘 횟수)."""
    out = {}
    for x in resets:
        key = f"{ROOM_NAMES[x.room_id]} {x.parameter}"
        d = out.setdefault(key, {"resets": 0, "short_returns": 0, "sensor": 0})
        d["resets"] += 1
        if x.cause == "sensor":
            d["sensor"] += 1
        elif x.back_s is not None and x.back_s <= SHORT_RETURN_S:
            d["short_returns"] += 1
    return dict(sorted(out.items()))


def bis0_eeg(get_vitals, room: int, n_ticks: int) -> dict:
    """BIS가 0으로 표시된 초의 원시 뇌파 δ 비율 (서버와 같은 계산: 최근 4초 EEG FFT, core/models.py)."""
    ts = [t for t in range(n_ticks) if (v := get_vitals(room, t)) is not None and v.bis == 0.0]
    ds = sorted(get_vitals(room, t).eeg_delta for t in ts if get_vitals(room, t).eeg_delta is not None)
    if not ds:
        return {"seconds": 0}
    return {"seconds": len(ts), "first_s": ts[0], "last_s": ts[-1], "delta_min_pct": ds[0],
            "delta_median_pct": statistics.median(ds), "delta_max_pct": ds[-1],
            "delta_ge_min_seconds": sum(1 for d in ds if d >= config.EEG_DELTA_ACTIVITY_MIN),
            "delta_activity_min_pct": config.EEG_DELTA_ACTIVITY_MIN}


def compute() -> dict:
    """벤치마크 전체를 계산해 결정적(재현 가능한) 결과와 실행 환경 값을 함께 돌려준다."""
    t_load = time.perf_counter()
    rp = RealCaseReplayer()
    asyncio.run(rp.load())
    n_ticks = rp.max_ticks
    load_s = time.perf_counter() - t_load

    # 생체신호 변환(EEG 대역 계산 포함)은 한 번만 하고 모든 조건에서 재사용
    t_conv = time.perf_counter()
    cache = {(r, t): rp.get_vitals(r, t) for r in ROOM_NAMES for t in range(n_ticks)}
    conv_s = time.perf_counter() - t_conv

    def get_vitals(r, t):
        return cache.get((r, t))

    onsets = load_onsets()
    rooms = list(ROOM_NAMES)

    raw = raw_baseline(get_vitals, rooms, n_ticks)
    runs = {}
    for arm, overrides in ARMS.items():
        runs[arm] = replay_agents(get_vitals, rooms, n_ticks, overrides, timed=(arm == "full"))
    mem_after = peak_memory_mb()

    arms = {"raw": summarize_arm(raw)}
    for arm, res in runs.items():
        arms[arm] = summarize_arm(res.episodes, res.sensor_alerts, res.alert_events)
    raw_total = arms["raw"]["alarms_total"]
    for arm, s in arms.items():
        s["label"] = ARM_LABELS[arm]
        s["reduction_vs_raw_pct"] = (round(100.0 * (1 - s["alarms_total"] / raw_total), 1)
                                     if raw_total else None)

    # 핵심 사건: 탐지 시각·지연, 빨강 여부, 사건 진행 중 1위 비율
    key_events = []
    for name, room, param, kind in KEY_EVENTS:
        onset = onsets[room]
        cond = [event_condition(name, get_vitals(room, t)) for t in range(n_ticks)]
        lo, hi = condition_interval(cond, int(onset))
        item = {"event": name, "room": ROOM_NAMES[room], "parameter": param, "kind": kind,
                "onset_s": onset, "event_interval_s": [lo, hi], "arms": {}}
        for arm in ("raw", *ARMS):
            eps = raw if arm == "raw" else runs[arm].episodes
            d = {}
            if kind == "alarm" or arm == "raw":
                ep = first_alarm_in_window(eps, room, param, onset)
                d["detected"] = ep is not None
                d["detect_s"] = ep.start if ep else None
                d["delay_s"] = (ep.start - onset) if ep else None
                d["first_level"] = ep.first_level if ep else None
                if arm != "raw" and ep is not None and ep.start >= onset - 60:
                    d["timer_resets_before_alarm"] = [
                        {"t_s": x.t, "out_s": x.out_s, "back_s": x.back_s, "cause": x.cause}
                        for x in resets_between(runs[arm].timer_resets, room, param, onset - 60, ep.start)]
            if kind == "sensor" and arm != "raw":
                st = first_sensor_in_window(runs[arm].sensor_alerts, room, param, onset)
                d["sensor_classified"] = st is not None
                d["sensor_s"] = st
                d["sensor_delay_s"] = (st - onset) if st is not None else None
            first_red = min((ep.red_at for ep in eps if ep.room_id == room and ep.parameter == param
                             and ep.reached_red and ep.red_at is not None and ep.red_at >= onset - 60),
                            default=None)
            d["first_red_s"] = first_red
            d["red_during_event"] = red_in_window(eps, room, param, lo - 60, hi)
            if arm != "raw":
                leaders = runs[arm].leaders[lo:hi]
                d["top1_ratio"] = round(sum(1 for x in leaders if x == room) / len(leaders), 3) if leaders else None
            item["arms"][arm] = d
        key_events.append(item)

    # 걸러낸 사건 유형별 수 (전체 시스템)
    filtered = {k: {ROOM_NAMES[r]: 0 for r in rooms} for k in SUPPRESSION_KINDS}
    for r, recs in runs["full"].suppression.items():
        for rec in recs:
            filtered.setdefault(rec["kind"], {ROOM_NAMES[x]: 0 for x in rooms})
            filtered[rec["kind"]][ROOM_NAMES[r]] += 1

    variants = {}
    for label, factory in VARIANTS.items():
        result = replay_agents(get_vitals, rooms, n_ticks, monitor_factory=factory)
        summary = summarize_arm(result.episodes, result.sensor_alerts, result.alert_events)
        summary["yellow_resets"] = len(result.timer_resets)
        summary["detection_s"] = {}
        for _, room, parameter, kind in KEY_EVENTS:
            if kind == "alarm":
                episode = first_alarm_in_window(result.episodes, room, parameter, onsets[room])
                summary["detection_s"][ROOM_NAMES[room]] = episode.start if episode else None
        variants[label] = summary

    ticks = runs["full"].tick_seconds
    deterministic = {
        "data": {"source": "demo/*.npz (VitalDB 시연 구간)", "rooms": ROOM_NAMES, "ticks": n_ticks,
                 "seconds_per_tick": 1, "onsets_s": {ROOM_NAMES[r]: onsets[r] for r in rooms}},
        "alarm_definition": "지표별 경보 사건 수 (경보 없음 → 경보 상태 1회, 같은 사건 안 노랑↔빨강 교체는 세지 않음)",
        "level_change_definition": "같은 경보 사건 안에서 노랑↔빨강 단계가 바뀐 횟수. ALERT 이벤트 수 = 경보 사건 수 + 단계 교체 수",
        "timer_reset_definition": (f"노랑 조건이 지속시간을 채우기 전에 정상 범위로 돌아와 타이머가 처음부터 다시 시작된 횟수. "
                                   f"짧은 복귀 = 정상 범위에 {SHORT_RETURN_S}초 이하만 머문 경우"),
        "detection_window_s": [-60, 300],
        "arms": arms,
        "limitation_variants": variants,
        "key_events": key_events,
        "filtered_events_full": filtered,
        "medication_full": {"suggestions": runs["full"].suggestions, "cancelled_by_emergency": runs["full"].cancelled},
        "timer_resets_full": summarize_resets(runs["full"].timer_resets),
        "or2_bis0_eeg": bis0_eeg(get_vitals, 2, n_ticks),
    }
    environment = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "load_s": round(load_s, 2),
        "vitals_conversion_ms_per_tick": round(1000 * conv_s / n_ticks, 3),
        "agent_ms_per_tick_mean": round(1000 * statistics.mean(ticks), 3),
        "agent_ms_per_tick_p95": round(1000 * sorted(ticks)[int(0.95 * (len(ticks) - 1))], 3),
        "agent_ms_per_tick_max": round(1000 * max(ticks), 3),
        "peak_memory_mb": round(mem_after, 1) if mem_after is not None else None,
    }
    return {"deterministic": deterministic, "environment": environment}


# ── 보고서 ─────────────────────────────────────────────────────

def pct(x) -> str:
    return "-" if x is None else f"{x:.1f}%"


# 주의: Markdown에서 "~"가 한 줄에 두 개 있으면 취소선이 되므로 범위 표기는 "\\~"로 쓴다
def render_markdown(res: dict) -> str:
    d, env = res["deterministic"], res["environment"]
    arms = d["arms"]
    order = ["raw", "duration_only", "full", "no_noise_filter", "no_sensor_check", "no_flush_delay"]
    L = []
    L.append("# 시연 데이터 벤치마크 결과")
    L.append("")
    L.append("> 자동 생성 파일입니다. 다시 만들기: `python evaluation/run_demo_benchmark.py`  ")
    L.append(f"> 데이터: 저장소의 `demo/` 4건(실제 VitalDB 수술 기록 시연 구간, 방마다 {d['data']['ticks']}초).  ")
    L.append("> 4건은 시연용으로 고른 사례라 일반화 근거가 아닙니다. 일반 성능은 `results/holdout.md`를 봅니다.")
    L.append("")
    L.append("## 1. 경보 수 비교")
    L.append("")
    L.append(f"경보 = {d['alarm_definition']}.")
    L.append("")
    L.append("| 조건 | 경보 수 | 빨강 경보 | 센서 점검 알림 | 원시 기준 대비 감소 |")
    L.append("|---|---:|---:|---:|---:|")
    for a in order:
        s = arms[a]
        L.append(f"| {s['label']} | {s['alarms_total']} | {s['red_alarms']} | "
                 f"{s['sensor_check_notices'] if a != 'raw' else '-'} | {pct(s['reduction_vs_raw_pct']) if a != 'raw' else '기준'} |")
    L.append("")
    L.append("### 방·지표별 경보 수 (① 원시 기준 → ② 지속시간만 → ③ 전체)")
    L.append("")
    params = [*PARAMS, "map_cum"]
    L.append("| 방 | " + " | ".join(p.upper() if p != "map_cum" else "MAP 누적" for p in params) + " | 합계 |")
    L.append("|---|" + "---:|" * (len(params) + 1))
    for room in d["data"]["rooms"].values():
        cells = []
        tot = {a: 0 for a in ("raw", "duration_only", "full")}
        for p in params:
            vals = [arms[a]["by_room_param"][room].get(p, 0) for a in ("raw", "duration_only", "full")]
            for a, v in zip(("raw", "duration_only", "full"), vals):
                tot[a] += v
            cells.append("·" if not any(vals) else f"{vals[0]}→{vals[1]}→{vals[2]}")
        cells.append(f"{tot['raw']}→{tot['duration_only']}→{tot['full']}")
        L.append(f"| {room} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("## 2. 핵심 사건 탐지")
    L.append("")
    L.append(f"사건 시작 = `selected_cases.csv`의 `event_onset_s − demo_start_s`. 탐지 = 사건 시작 "
             f"{d['detection_window_s'][0]}초 ~ +{d['detection_window_s'][1]}초 안에 해당 지표 경보(또는 센서 점검 분류)가 나옴. "
             "지연이 음수면 사건 정의 시각보다 먼저 경고한 것.")
    L.append("")
    L.append("| 사건 | 사건 시작 | 조건 | 첫 경보(분류) | 지연 | 첫 빨강 | 사건 중 빨강 | 사건 중 1위 비율 |")
    L.append("|---|---|---|---|---:|---|---|---:|")
    for ev in d["key_events"]:
        for a in ("raw", "duration_only", "full", "no_sensor_check"):
            x = ev["arms"][a]
            if ev["kind"] == "sensor" and a != "raw":
                first = f"센서 점검 {mmss(x['sensor_s'])}" if x["sensor_classified"] else "분류 안 됨"
                delay = mmss(x["sensor_delay_s"])
            else:
                first = f"{x['first_level']} {mmss(x['detect_s'])}" if x.get("detected") else "탐지 안 됨"
                delay = mmss(x["delay_s"])
            top = "-" if a == "raw" else pct(100 * x["top1_ratio"]) if x["top1_ratio"] is not None else "-"
            L.append(f"| {ev['event']} | {mmss(ev['onset_s'])} | {ARM_LABELS[a].split(' (')[0]} | {first} | {delay} | "
                     f"{mmss(x['first_red_s'])} | {'예' if x['red_during_event'] else '아니오'} | {top} |")
    L.append("")
    L.append("- 사건 진행 구간: 사건 시작부터 D-09 기준(저혈압 MAP<65, BIS 40\\~60 밖, 센서 SQI<50 또는 BIS 0)이 "
             "60초 연속 풀린 시점까지 — " + ", ".join(
                 f"{ev['event']} {mmss(ev['event_interval_s'][0])}\\~{mmss(ev['event_interval_s'][1])}"
                 for ev in d["key_events"]) + ".")
    L.append("- OR-2 센서 문제는 실제 위험이 아니므로 '사건 중 빨강 = 아니오', '1위 비율이 낮음'이 바람직한 결과입니다.")
    L.append("")
    L.append("## 3. 걸러낸 사건 (③ 전체 시스템)")
    L.append("")
    rooms = list(d["data"]["rooms"].values())
    L.append("| 유형 | " + " | ".join(rooms) + " | 합계 |")
    L.append("|---|" + "---:|" * (len(rooms) + 1))
    for k, label in SUPPRESSION_KINDS.items():
        row = d["filtered_events_full"].get(k, {})
        L.append(f"| {label} | " + " | ".join(str(row.get(r, 0)) for r in rooms) + f" | {sum(row.values())} |")
    L.append("")
    m = d["medication_full"]
    L.append(f"투약 조정 제안(규칙 기반) {m['suggestions']}건, 이 중 응급(빨강) 진입으로 자동 취소 {m['cancelled_by_emergency']}건.")
    L.append("")
    e = d["or2_bis0_eeg"]
    if e.get("seconds"):
        L.append(f"OR-2에서 BIS가 0으로 표시된 {e['seconds']}초({mmss(e['first_s'])}\\~{mmss(e['last_s'])}) 동안 원시 뇌파의 δ 비율: "
                 f"최소 {e['delta_min_pct']:g}%, 중앙값 {e['delta_median_pct']:g}%, 최대 {e['delta_max_pct']:g}% "
                 f"(δ {e['delta_activity_min_pct']:g}% 이상인 초 {e['delta_ge_min_seconds']}/{e['seconds']}). "
                 "계산: 최근 4초 EEG를 FFT해 1\\~30 Hz 파워 중 1\\~4 Hz 비율 (`core/models.py`).")
        L.append("")
    L += render_level_and_resets(d, order)
    L.append("## 5. 처리 시간·메모리 (실행 환경마다 다름)")
    L.append("")
    L.append("| 항목 | 값 |")
    L.append("|---|---|")
    L.append(f"| 에이전트 처리 시간 (방 4개 감시·투약 제안 + 감독, 1틱) | 평균 {env['agent_ms_per_tick_mean']} ms, "
             f"95% {env['agent_ms_per_tick_p95']} ms, 최대 {env['agent_ms_per_tick_max']} ms |")
    L.append(f"| 생체신호 변환 (EEG 대역 계산 포함, 방 4개 1틱) | 평균 {env['vitals_conversion_ms_per_tick']} ms |")
    L.append(f"| 최대 메모리 (벤치마크 전체 프로세스) | {env['peak_memory_mb']} MB |")
    L.append(f"| 실행 환경 | Python {env['python']}, {env['platform']}, {env['measured_at']} |")
    L.append("")
    L.append("1틱 = 실제 1초이므로, 처리 시간이 1초보다 충분히 짧으면 실시간 재생에 여유가 있습니다.")
    L.append("")
    return "\n".join(L)


def render_level_and_resets(d: dict, order) -> list:
    arms = d["arms"]
    L = ["## 4. 단계 교체와 노랑 타이머 초기화", ""]
    L.append(f"- 단계 교체: {d['level_change_definition']}.")
    L.append(f"- 타이머 초기화: {d['timer_reset_definition']}.")
    L.append("")
    L.append("| 조건 | 경보 사건 | 단계 교체 | ALERT 이벤트 | 단계 교체가 있었던 방·지표 |")
    L.append("|---|---:|---:|---:|---|")
    for a in order:
        s = arms[a]
        ev = "-" if s["alert_events"] is None else str(s["alert_events"])
        where = ", ".join(f"{k} {v}" for k, v in s["level_changes_by_room_param"].items()) or "-"
        L.append(f"| {s['label'].split(' (')[0]} | {s['alarms_total']} | {s['level_changes']} | {ev} | {where} |")
    L.append("")
    L.append("① 원시 기준은 에이전트를 쓰지 않으므로 ALERT 이벤트가 없습니다 (단계 교체는 매초 판정의 노랑↔빨강 전환 수).")
    L.append("")
    L.append("### ③ 전체 시스템의 노랑 타이머 초기화")
    L.append("")
    L.append("| 방·지표 | 초기화 | 짧은 복귀 | 센서 점검으로 멈춤 |")
    L.append("|---|---:|---:|---:|")
    for k, v in d["timer_resets_full"].items():
        L.append(f"| {k} | {v['resets']} | {v['short_returns']} | {v['sensor']} |")
    L.append("")
    L.append("핵심 사건의 첫 경보 전(사건 시작 60초 전 ~ 첫 경보) 초기화: " + "; ".join(
        f"{ev['event']} {len(ev['arms']['full'].get('timer_resets_before_alarm', []))}회"
        for ev in d["key_events"] if ev["kind"] == "alarm") + ".")
    L.append("")
    return L


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="저장된 results/benchmark.json과 결정적 결과가 같은지 확인")
    ap.add_argument("--out", default=str(RESULTS_DIR), help="결과 저장 폴더")
    args = ap.parse_args()

    logging.disable(logging.WARNING)   # 에이전트의 경보 로그는 출력하지 않음 (결과는 파일로 저장)
    res = compute()
    out = Path(args.out)
    if args.check:
        saved = json.loads((RESULTS_DIR / "benchmark.json").read_text(encoding="utf-8"))
        same = json.loads(json.dumps(res["deterministic"])) == saved["deterministic"]
        print("재현 확인:", "저장된 결과와 같음" if same else "저장된 결과와 다름 → python evaluation/run_demo_benchmark.py로 다시 저장")
        return 0 if same else 1

    out.mkdir(parents=True, exist_ok=True)
    (out / "benchmark.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    comparison = ["", "## 알려진 한계 비교 실험", "",
                  "기본 설정은 바꾸지 않았다. 같은 시연 구간에서 평가용 변형을 비교했다.", "",
                  "| 조건 | 경보 | 빨강 | 단계 교체 | 노랑 타이머 초기화 | OR-3 탐지 | OR-4 탐지 |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
    for label, row in res["deterministic"]["limitation_variants"].items():
        comparison.append(
            f"| {label} | {row['alarms_total']} | {row['red_alarms']} | "
            f"{row['level_changes']} | {row['yellow_resets']} | "
            f"{mmss(row['detection_s']['OR-3'])} | {mmss(row['detection_s']['OR-4'])} |"
        )
    (out / "benchmark.md").write_text(
        render_markdown(res).rstrip() + "\n" + "\n".join(comparison) + "\n", encoding="utf-8",
    )
    a = res["deterministic"]["arms"]
    print(f"경보 수: 원시 {a['raw']['alarms_total']} → 지속시간만 {a['duration_only']['alarms_total']} "
          f"→ 전체 {a['full']['alarms_total']} (원시 대비 {a['full']['reduction_vs_raw_pct']}% 감소)")
    print(f"저장: {out / 'benchmark.json'}, {out / 'benchmark.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
