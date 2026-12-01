"""#10 시연 데이터 벤치마크: 실제 VitalDB 시연 구간(demo/, 4개 방 × 16분)에서 경보 방식별로 비교한다.

비교 조건
  raw              원시 기준: '주의' 기준값을 벗어날 때마다 1회 (지속시간·잡음 처리 없음)
  duration_only    1분 지속 규칙만 (순간 잡음 필터·SQI 센서 판별·MAP 상승 빨강 지연 끔)
  full             전체 시스템
  no_*             전체에서 한 기능씩 끈 것 (ablation)

측정
  경보 수·감소율, 라벨 사건 탐지 지연, 억제 유형별 건수, 1위 시간 비율(사건 중 해당 방이 1위였던 비율),
  1틱 처리 시간, 최대 메모리
라벨 사건 (데이터에서 직접 계산, DECISIONS D-07 시연 구간)
  OR-3 저혈압   MAP<65가 60초 이상 이어지기 시작한 시각 → MAP 저하 경보까지
  OR-3 심각     MAP<55 첫 시각 → MAP 빨강까지
  OR-4 각성위험 BIS>60(SQI≥50)이 60초 이상 이어지기 시작한 시각 → BIS 상승 경보까지

실행 (저장소 최상위에서, 인터넷 불필요): python evaluation/run_demo_benchmark.py
출력: results/benchmark.json, results/benchmark.md
"""
import asyncio
import json
import os
import statistics
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data.real_replayer import RealCaseReplayer
from evaluation.common import (
    CONDITIONS,
    mmss,
    pct,
    peak_memory_mb,
    percentile,
    raw_threshold_alarms,
    run_agents,
)

ROOM = {1: "OR-1", 2: "OR-2", 3: "OR-3", 4: "OR-4"}
OUT = "results"


def first_run(values, cond, min_len):
    """cond(값)이 min_len초 이상 이어지는 첫 구간의 (시작, 끝). 값 없음(None)은 직전 상태 유지."""
    st, prev = None, False
    for i, x in enumerate(values + [None]):
        ok = prev if x is None else cond(x)
        if i == len(values):
            ok = False
        if ok and st is None:
            st = i
        if not ok and st is not None:
            if i - st >= min_len:
                return st, i
            st = None
        prev = ok
    return None, None


def label_events(rp):
    def series(room, key):
        return [getattr(rp.get_vitals(room, t), key) for t in range(rp.rooms[room].length)]

    m3 = series(3, "map")
    bis4, sqi4 = series(4, "bis"), series(4, "sqi")
    clean_m3 = [None if (x is not None and (x < 20 or x > 200)) else x for x in m3]
    h0, h1 = first_run(clean_m3, lambda x: x < 65, 60)
    s0 = next((i for i, x in enumerate(clean_m3) if x is not None and x < 55), None)
    b = [None if (x is None or (q is not None and q < 50)) else x for x, q in zip(bis4, sqi4)]
    b0, b1 = first_run(b, lambda x: x > 60, 60)
    return [
        {"id": "or3_hypotension", "room": 3, "parameter": "map", "kind": "low", "onset": h0, "end": h1,
             "label": "OR-3 저혈압 (MAP<65, 60초 이상)"},
        {"id": "or3_severe", "room": 3, "parameter": "map", "kind": "red", "onset": s0, "end": h1,
             "label": "OR-3 심각 저혈압 (MAP<55)"},
        {"id": "or4_bis", "room": 4, "parameter": "bis", "kind": "high", "onset": b0, "end": b1,
             "label": "OR-4 각성 위험 (BIS>60, 60초 이상)"},
    ]


def detect(alerts, ev):
    """사건 시작 5분 전 ~ 사건 끝 사이에서 해당 방·지표의 첫 경보 시각과 지연(초)."""
    if ev["onset"] is None:
        return None, None
    for a in sorted(alerts, key=lambda a: a["t"]):
        if a["room"] != ev["room"] or a["parameter"] != ev["parameter"]:
            continue
        if not (ev["onset"] - 300 <= a["t"] <= (ev["end"] or 1e9)):
            continue
        if ev["kind"] == "red" and a.get("level") != "red":
            continue
        if ev["kind"] in ("low", "red") and a.get("value") is not None and a.get("threshold") is not None \
                and a["value"] > a["threshold"]:
            continue
        if ev["kind"] == "high" and a.get("value") is not None and a.get("threshold") is not None \
                and a["value"] < a["threshold"]:
            continue
        return a["t"], a["t"] - ev["onset"]
    return None, None


def summarize(name, label, res, events, n_raw):
    alerts = res.alerts
    by_param = Counter(a["parameter"] for a in alerts)
    det = {}
    for ev in events:
        t, d = detect(alerts, ev)
        det[ev["id"]] = {"detected": t is not None, "alarm_t": t, "delay_s": d}
    lead = {}
    for ev in events:
        if ev["onset"] is None or ev["end"] is None or ev["kind"] == "red":
            continue
        span = res.ranking[ev["onset"]:ev["end"]]

        lead[ev["id"]] = {"first": pct(sum(1 for rk in span if rk[0][0] == ev["room"] and rk[0][1] > 0), len(span)),
                              "top2": pct(sum(1 for rk in span if ev["room"] in [x[0] for x in rk[:2]]), len(span))}
    overall_lead = {ROOM[r]: pct(sum(1 for x in res.leader if x == r), len(res.leader)) for r in res.rooms}
    overall_lead["없음"] = pct(sum(1 for x in res.leader if x is None), len(res.leader))
    supp = Counter(s.get("kind") for s in res.suppressions)
    return {
        "condition": name, "label": label,
        "alarms": len(alerts), "red": sum(1 for a in alerts if a["level"] == "red"),
        "sensor_alerts": len(res.sensor_alerts),
        "reduction_vs_raw_pct": pct(n_raw - len(alerts), n_raw),
        "alarms_by_parameter": dict(sorted(by_param.items())),
        "alarms_by_room": {ROOM[r]: sum(1 for a in alerts if a["room"] == r) for r in res.rooms},
        "detection": det, "leader_during_event_pct": lead, "leader_time_pct": overall_lead,
        "suppressions_by_kind": dict(sorted(supp.items())), "max_level": {ROOM[r]: v for r, v in res.max_level.items()},
        "tick_ms_mean": round(statistics.mean(res.tick_ms), 3), "tick_ms_p95": round(percentile(res.tick_ms, 95), 3),
        "alert_log": [{"t": a["t"], "time": mmss(a["t"]), "room": ROOM[a["room"]], "level": a["level"],
                        "parameter": a["parameter"], "message": a["message"]} for a in sorted(alerts, key=lambda a: a["t"])],
    }


def write_md(out, path):
    rows = out["conditions"]
    ev = out["events"]
    L = []
    L.append("# 시연 데이터 벤치마크 (#10)\n")
    L.append(f"- 데이터: 실제 VitalDB 시연 구간 `demo/` 4개 방 × {out['ticks']}초 ({out['ticks'] // 60}분), 케이스 "
             + ", ".join(f"{k} {v}" for k, v in out["cases"].items()))
    L.append(f"- 실행: `python evaluation/run_demo_benchmark.py` · 생성 {out['generated_at']}")
    L.append("- 원시 기준 = 감시 에이전트와 같은 '주의' 기준값(MAP·SpO2·HR·BIS·EtCO2·체온)을 벗어날 때마다 1회. "
             "지속시간·잡음·센서 판별 없음\n")
    L.append("## 라벨 사건 (데이터에서 계산)\n")
    L.append("| 사건 | 시작 | 끝 |\n|---|---|---|")
    for e in ev:
        L.append(f"| {e['label']} | {mmss(e['onset'])} | {mmss(e['end'])} |")
    L.append("\n## 조건별 결과\n")
    L.append("| 조건 | 경보 수 | 빨강 | 원시 대비 감소 | OR-3 저혈압 지연 | OR-3 빨강 지연 | OR-4 BIS 지연 "
             "| 저혈압 중 OR-3 1위 | BIS 이탈 중 OR-4 1위 | 센서 점검 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    L.append(f"| 원시 기준 | {out['raw']['alarms']} | - | - | 0:00 (정의상) | - | 0:00 (정의상) | - | - | - |")

    def d(r, k):
        x = r["detection"][k]
        return mmss(x["delay_s"]) if x["detected"] else "**놓침**"

    def ld(r, k):
        v = r["leader_during_event_pct"].get(k)
        return "-" if v is None else f"{v['first']}% / {v['top2']}%"
    for r in rows:
        red = f"{r['reduction_vs_raw_pct']}%" if r["reduction_vs_raw_pct"] is not None else "-"
        L.append(f"| {r['label']} | {r['alarms']} | {r['red']} | {red} | {d(r, 'or3_hypotension')} | "
                 f"{d(r, 'or3_severe')} | {d(r, 'or4_bis')} | {ld(r, 'or3_hypotension')} | {ld(r, 'or4_bis')} | "
                 f"{r['sensor_alerts']} |")
    full = next(r for r in rows if r["condition"] == "full")
    L.append("\n지연 = 사건 시작 → 첫 경보 (분:초, 음수는 사건 시작 전에 울림). 1분 지속 규칙 때문에 전체 시스템의 노랑 경보는 "
             "기준을 넘고 약 1분 뒤에 나간다. 빨강(MAP<55)은 즉시.")
    L.append("1위 비율 = 사건 동안 그 방이 1위였던 비율 / 2위 안에 든 비율. "
             "OR-4 BIS 이탈(8:46~10:54) 동안 OR-3는 MAP 55~65 저혈압이 5분째 이어지는 중(중간에 MAP<55 빨강 2회)이라 "
             "OR-3가 1위, OR-4가 2위다. MAP 가중치(8)가 BIS(5)보다 커서(config.PRIORITY_PARAM_WEIGHTS) 저혈압이 앞선다.\n")
    L.append("## 원시 기준 경보 수 (지표별)\n")
    L.append("| 지표 | 원시 기준 | 전체 시스템 |\n|---|---|---|")
    for p in sorted(set(out["raw"]["by_parameter"]) | set(full["alarms_by_parameter"])):
        L.append(f"| {p} | {out['raw']['by_parameter'].get(p, 0)} | {full['alarms_by_parameter'].get(p, 0)} |")
    L.append("\n## 전체 시스템: 걸러낸 사건 (억제 유형)\n")
    L.append("| 유형 | 건수 | 뜻 |\n|---|---|---|")
    mean = {"artifact": "순간 잡음 (30% 급변 후 5초 안 복귀, 불가능 값)", "sensor_fault": "센서 문제 (SQI<50 등) → 센서 점검으로 분류",
            "flush": "동맥관 세척 의심 (MAP 상승 60초 미만)", "transient": "5초 이상 이탈했지만 60초 전에 회복"}
    for k, v in full["suppressions_by_kind"].items():
        L.append(f"| {k} | {v} | {mean.get(k, '')} |")
    L.append("\n## 전체 시스템: 1위 시간 비율 (16분 중)\n")
    L.append(" · ".join(f"{k} {v}%" for k, v in full["leader_time_pct"].items()))
    L.append("\n## 전체 시스템: 경보 목록\n")
    L.append("| 시각 | 방 | 단계 | 내용 |\n|---|---|---|---|")
    for a in full["alert_log"]:
        L.append(f"| {a['time']} | {a['room']} | {a['level']} | {a['message']} |")
    L.append("\n## 처리 성능\n")
    L.append(f"- 1틱(4개 방 + 감독) 처리 시간: 평균 {full['tick_ms_mean']} ms, 95% {full['tick_ms_p95']} ms "
             f"(1초 주기 대비 여유 충분)")
    if out["peak_memory_mb"] is not None:
        L.append(f"- 최대 메모리 (모든 조건 연속 실행): {out['peak_memory_mb']:.0f} MB")
    L.append("\n## 해석과 한계\n")
    L.append("- 4개 케이스 16분짜리 시연 구간 1개에 대한 결과다. 일반화 성능은 `results/holdout.md`(#11) 참고")
    L.append("- 원시 기준의 '경보 수'는 사람이 실제로 들었을 알람 수의 근사치다 (실제 모니터는 기종마다 지연·묶음 규칙이 다름)")
    L.append("- 전체 시스템의 체온·서맥 경보는 실제 값(체온 35.1~35.3°C, HR 48~49)에 대한 것이라 라벨 외지만 가짜 경보는 아니다")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    rp = RealCaseReplayer()
    asyncio.run(rp.load())
    n = rp.max_ticks
    rooms = sorted(rp.rooms)
    events = label_events(rp)
    raw = raw_threshold_alarms(rp.get_vitals, rooms, n)

    results = []
    for name, (label, ov) in CONDITIONS.items():
        t0 = time.time()
        res = run_agents(rp.get_vitals, rooms, n, ov)
        results.append(summarize(name, label, res, events, len(raw)))
        print(f"  {label:32s} 경보 {results[-1]['alarms']:3d}  ({time.time() - t0:.1f}초)")

    out = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "ticks": n, "cases": {ROOM[r]: rp.rooms[r].caseid for r in rooms},
        "events": events,
        "raw": {"alarms": len(raw), "by_parameter": dict(sorted(Counter(a["parameter"] for a in raw).items())),
                 "by_room": {ROOM[r]: sum(1 for a in raw if a["room"] == r) for r in rooms}},
        "conditions": results, "peak_memory_mb": peak_memory_mb(),
    }
    with open(f"{OUT}/benchmark.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    write_md(out, f"{OUT}/benchmark.md")
    full = next(r for r in results if r["condition"] == "full")
    print(f"원시 기준 {len(raw)}회 → 전체 시스템 {full['alarms']}회 ({full['reduction_vs_raw_pct']}% 감소)")
    print(f"→ {OUT}/benchmark.md, {OUT}/benchmark.json")


if __name__ == "__main__":
    main()
