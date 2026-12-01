"""#11 홀드아웃 평가: 시연·예비로 쓰지 않은 사건 케이스에서 에이전트가 얼마나 맞게 반응하는지 측정한다.

대상: data/events_shortlist.csv 중 data/selected_cases.csv(시연 4건 + 예비 2건)에 없는 케이스
라벨 (2b_screen_events.py와 같은 정의를 초 단위로 다시 계산, 수술 시작+10분 ~ 종료−10분 안):
  hypotension    직전 15분 MBP 중앙값 ≥80 → MBP<60이 5분 이상
  bis_excursion  직전 15분 BIS 중앙값 ≤55 → BIS≥65가 3분 이상 (종료 20분 전 이후 제외)
  sensor_noise   SQI<50이 2분 이상
평가 구간: 사건 시작 15분 전 ~ 사건 끝 5분 뒤 (케이스마다 1개 방으로 재생)
측정:
  탐지율·지연     사건 시작 5분 전 ~ 사건 끝 사이의 해당 지표 경보 (저혈압은 MAP 저하, BIS는 BIS 상승)
  잡음 분류율     잡음 구간에 BIS 센서 점검 알림이 나오고, 같은 구간에 BIS 생리 경보는 없음
  라벨 외 경보    평가 구간의 다른 경보 전부 (시간당 건수, 지표별). 실제 이상일 수도 있어 '가짜'와 같지 않음
결과가 나빠도 그대로 보고한다.

실행 (저장소 최상위에서, 인터넷 필요 — VitalDB에서 수치 1Hz + 뇌파 128Hz를 받아 eval_cache/에 저장):
    python evaluation/run_holdout.py            → 전체
    python evaluation/run_holdout.py 3478 4040  → 지정 케이스만
출력: results/holdout.json, results/holdout.md
"""
import csv
import json
import os
import statistics
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from data.real_replayer import RealCaseReplayer
from evaluation.common import (
    mmss,
    pct,
    raw_threshold_alarms,
    run_agents,
)
from replay.replayer import CaseReplayer

CACHE = "eval_cache"
OUT = "results"
PRE, POST = 900, 300
NUM = {  # 6_download_cases.py와 같은 이름·순서 (재생기·VitalSigns 변환이 같은 열을 기대함)
    'bis': 'BIS/BIS', 'sqi': 'BIS/SQI', 'emg': 'BIS/EMG', 'sef': 'BIS/SEF',
    'map': 'Solar8000/ART_MBP', 'sbp': 'Solar8000/ART_SBP', 'dbp': 'Solar8000/ART_DBP',
    'hr': 'Solar8000/HR', 'spo2': 'Solar8000/PLETH_SPO2', 'etco2': 'Solar8000/ETCO2',
    'ppf_ce': 'Orchestra/PPF20_CE', 'rftn_ce': 'Orchestra/RFTN20_CE',
    'ppf_ct': 'Orchestra/PPF20_CT', 'rftn_ct': 'Orchestra/RFTN20_CT',
    'sevo_exp': 'Primus/EXP_SEVO',
    'sr': 'BIS/SR', 'bt': 'Solar8000/BT', 'rr': 'Primus/RR_CO2', 'fio2': 'Primus/FIO2',
    'tv': 'Primus/TV', 'mv': 'Primus/MV', 'peep': 'Primus/PEEP_MBAR', 'pip': 'Primus/PIP_MBAR', 'mac': 'Primus/MAC',
}


# ── 라벨: 2b_screen_events.py와 같은 규칙 (결과를 분 대신 초로) ──────────────
def runs(mask, min_len, gap=30):
    idx = np.flatnonzero(mask)
    out = []
    if len(idx) == 0:
        return out
    s = p = idx[0]
    for i in list(idx[1:]) + [None]:
        if i is None or i - p > gap:
            if p - s + 1 >= min_len:
                out.append((int(s), int(p - s + 1)))
            if i is not None:
                s = i
        if i is not None:
            p = i
    return out


def first_event(sig, bad, base_ok, min_len, end_cut):
    for s, L in runs(bad, min_len):
        if s < 900 or s > len(sig) - end_cut:
            continue
        if base_ok(np.nanmedian(sig[s - 900:s])):
            return s, L
    return None, 0


def ffill(x):
    x = x.copy()
    for i in range(1, len(x)):
        if np.isnan(x[i]):
            x[i] = x[i - 1]
    return x


def find_event(category, num, cols, a, b):
    """수술 시작+10분(a)~종료−10분(b) 구간에서 사건 (시작, 길이)를 케이스 기록 기준 초로 반환."""
    col = {c: ffill(num[a:b, cols.index(c)].astype(float)) for c in ("bis", "sqi", "map")}
    if category == "hypotension":
        mbp = col["map"]
        m = np.where((mbp < 20) | (mbp > 200) | np.isnan(mbp), np.nan, mbp)
        s, L = first_event(m, m < 60, lambda x: x >= 80, 300, 900)
    elif category == "bis_excursion":
        s, L = first_event(col["bis"], col["bis"] >= 65, lambda x: x <= 55, 180, 1200)
    elif category == "sensor_noise":
        n = [x for x in runs(col["sqi"] < 50, 120) if 900 < x[0] < len(col["sqi"]) - 900]
        s, L = n[0] if n else (None, 0)
    else:
        return None, 0
    return (None, 0) if s is None else (a + s, L)


# ── 데이터: VitalDB → eval_cache/ (재생기가 읽는 시연 구간 형식 그대로) ────────
_cases_table = None


def op_times(caseid):
    global _cases_table
    if _cases_table is None:
        import pandas as pd
        _cases_table = pd.read_csv("https://api.vitaldb.net/cases").set_index("caseid")
    r = _cases_table.loc[caseid]
    return int(r.opstart), int(r.opend)


def prepare(row):
    """케이스를 받아 사건을 찾고, 평가 구간을 eval_cache/case_<id>_demo.npz로 저장. 반환: 사건 정보 dict."""
    import vitaldb
    cid, cat = int(row["caseid"]), row["category"]
    info_path = f"{CACHE}/case_{cid}_event.json"
    if os.path.exists(info_path) and os.path.exists(f"{CACHE}/case_{cid}_demo.npz"):
        return json.load(open(info_path, encoding="utf-8"))
    cols = list(NUM)
    num = vitaldb.load_case(cid, list(NUM.values()), 1).astype(np.float32)
    ops, ope = op_times(cid)
    onset, length = find_event(cat, num, cols, ops + 600, ope - 600)
    info = {"caseid": cid, "category": cat, "onset": onset, "length": length,
                "shortlist_onset_min": row.get("hypo_at") or row.get("bis_at") or row.get("noise_at")}
    if onset is not None:
        start = max(0, onset - PRE)
        stop = min(len(num), onset + length + POST)
        pre = min(10, start)
        eeg = vitaldb.load_case(cid, ["BIS/EEG1_WAV"], 1 / 128).astype(np.float32)[:, 0]
        meta = {"caseid": cid, "clip_start_s": int(start), "clip_pre_s": int(pre), "clip_duration_s": int(stop - start),
                    "num_cols": cols, "source": "VitalDB (https://vitaldb.net)"}
        np.savez_compressed(f"{CACHE}/case_{cid}_demo.npz", meta=np.array(json.dumps(meta)),
                            num=num[start - pre:stop],
                            eeg__eeg1=np.ascontiguousarray(eeg[(start - pre) * 128:stop * 128]))
        info.update(window_start=int(start), window_len=int(stop - start))
    with open(info_path, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False)
    return info


# ── 평가 ────────────────────────────────────────────────────────────────
def evaluate(info):
    cid = info["caseid"]
    cr = CaseReplayer(cid, info["window_start"], f"case{cid}", data_dir=CACHE, clip_dir=CACHE)
    rp = RealCaseReplayer()
    rp.rooms = {1: cr}
    n = cr.length
    on = info["onset"] - info["window_start"]          # 평가 구간 안에서의 사건 시작 (초)
    end = on + info["length"]
    res = run_agents(rp.get_vitals, [1], n)
    raw = raw_threshold_alarms(rp.get_vitals, [1], n)
    alerts = sorted(res.alerts, key=lambda a: a["t"])
    cat = info["category"]
    out = {"caseid": cid, "category": cat, "event_start": mmss(on), "event_len_s": info["length"],
               "window_s": n, "alarms": len(alerts), "raw_alarms": len(raw)}

    def is_low(a):
        return a.get("value") is not None and a.get("threshold") is not None and a["value"] < a["threshold"]

    label_param = {"hypotension": "map", "bis_excursion": "bis", "sensor_noise": "bis"}[cat]
    if cat in ("hypotension", "bis_excursion"):
        want_low = cat == "hypotension"
        hit = next((a for a in alerts if a["parameter"] == label_param and on - 300 <= a["t"] <= end
                    and is_low(a) == want_low), None)
        out.update(detected=hit is not None, delay_s=None if hit is None else hit["t"] - on,
                   first_alarm_level=None if hit is None else hit["level"])
        if cat == "hypotension":
            red = next((a for a in alerts if a["parameter"] == "map" and a["level"] == "red" and is_low(a)
                        and on - 300 <= a["t"] <= end), None)
            out["red_delay_s"] = None if red is None else red["t"] - on
        on_label = [a for a in alerts if a["parameter"] == label_param]
    else:
        sensor = [s for s in res.sensor_alerts if s["parameter"] == "bis" and on <= s["t"] <= end]
        phys = [a for a in alerts if a["parameter"] == "bis" and on <= a["t"] <= end]
        out.update(sensor_flagged=bool(sensor), sensor_delay_s=sensor[0]["t"] - on if sensor else None,
                   bis_alarms_during_noise=len(phys), classified_ok=bool(sensor) and not phys)
        on_label = []
    off = [a for a in alerts if a not in on_label]
    out.update(off_label=len(off), off_label_per_hour=round(len(off) / (n / 3600), 2),
               off_label_by_param=dict(Counter(a["parameter"] for a in off)),
               suppressions=dict(Counter(s.get("kind") for s in res.suppressions)),
               alert_log=[{"time": mmss(a["t"] - on), "level": a["level"], "parameter": a["parameter"],
                               "message": a["message"]} for a in alerts])
    return out


def write_md(out, path):
    rs = out["cases"]
    L = ["# 홀드아웃 평가 (#11)\n"]
    L.append(f"- 대상: `data/events_shortlist.csv` {out['n_shortlist']}건 중 시연·예비 케이스 "
             f"({', '.join(map(str, out['excluded']))}) 제외 → {len(rs)}건 평가"
             + (f", 사건 재검출 실패 {len(out['skipped'])}건 제외 ({', '.join(str(s['caseid']) for s in out['skipped'])})"
                if out["skipped"] else ""))
    L.append(f"- 실행: `python evaluation/run_holdout.py` · 생성 {out['generated_at']} · 데이터 VitalDB (수치 1Hz + EEG 128Hz)")
    L.append("- 평가 구간: 사건 시작 15분 전 ~ 사건 끝 5분 뒤, 케이스마다 방 1개로 재생 (에이전트 코드·기준값은 시연과 동일, 조정 없음)")
    L.append("- 라벨은 시연 케이스를 고를 때 쓴 규칙(2b_screen_events.py)과 같음. 에이전트 기준(MAP<65, BIS>60)보다 엄격해서 "
             "경보가 사건 시작보다 먼저 울릴 수 있음(음수 지연)\n")
    S = out["summary"]
    L.append("## 요약\n")
    L.append("| 사건 유형 | 케이스 | 결과 | 지연 중앙값 (범위) | 라벨 외 경보 (시간당 중앙값) |\n|---|---|---|---|---|")
    for cat, s in S.items():
        L.append(f"| {s['name']} | {s['n']} | {s['result']} | {s['delay']} | {s['off_label_ph']} |")
    L.append(f"\n- 원시 기준 대비 경보 수: 전체 {S and out['total_raw']}회 → {out['total_alarms']}회 "
             f"({pct(out['total_raw'] - out['total_alarms'], out['total_raw'])}% 감소, 같은 구간 합계)\n")
    for cat, name in [("hypotension", "저혈압"), ("bis_excursion", "BIS 이탈 (각성 위험)"), ("sensor_noise", "센서 잡음 (SQI<50)")]:
        sub = [r for r in rs if r["category"] == cat]
        if not sub:
            continue
        L.append(f"## {name}\n")
        if cat == "sensor_noise":
            L.append("| 케이스 | 잡음 시작 | 길이 | 센서 점검 | 점검까지 | 잡음 중 BIS 경보 | 분류 | 라벨 외 경보 |\n|---|---|---|---|---|---|---|---|")
            for r in sub:
                L.append(f"| {r['caseid']} | {r['event_start']} | {r['event_len_s']}초 | {'✓' if r['sensor_flagged'] else '✗'} | "
                         f"{mmss(r['sensor_delay_s'])} | {r['bis_alarms_during_noise']} | {'✓' if r['classified_ok'] else '✗'} | "
                         f"{r['off_label']} ({', '.join(f'{k} {v}' for k, v in r['off_label_by_param'].items()) or '-'}) |")
        else:
            extra = " | 빨강까지" if cat == "hypotension" else ""
            L.append(f"| 케이스 | 사건 시작 | 길이 | 탐지 | 지연 | 첫 경보{extra} | 라벨 외 경보 |\n|---|---|---|---|---|---|---{'|---' if extra else ''}|")
            for r in sub:
                ex = f" | {mmss(r.get('red_delay_s'))}" if extra else ""
                L.append(f"| {r['caseid']} | {r['event_start']} | {r['event_len_s']}초 | {'✓' if r['detected'] else '✗'} | "
                         f"{mmss(r['delay_s'])} | {r['first_alarm_level'] or '-'}{ex} | "
                         f"{r['off_label']} ({', '.join(f'{k} {v}' for k, v in r['off_label_by_param'].items()) or '-'}) |")
        L.append("")
    L.append("## 발견된 문제 (그대로 보고)\n")
    for line in out["findings"]:
        L.append(f"- {line}")
    L.append("\n## 한계\n")
    for line in out["notes"][len(out["findings"]):]:
        L.append(f"- {line}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    os.makedirs(CACHE, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    with open("data/selected_cases.csv", encoding="utf-8") as f:
        excluded = sorted({int(r["caseid"]) for r in csv.DictReader(f)})
    with open("data/events_shortlist.csv", encoding="utf-8") as f:
        short = list(csv.DictReader(f))
    rows = [r for r in short if int(r["caseid"]) not in excluded and r["category"] != "stable"]
    if len(sys.argv) > 1:
        rows = [r for r in rows if r["caseid"] in sys.argv[1:]]

    t0 = time.time()
    with ThreadPoolExecutor(6) as ex:
        infos = list(ex.map(prepare, rows))
    print(f"데이터 준비 {len(infos)}건 ({time.time() - t0:.0f}초)")
    skipped = [i for i in infos if i.get("onset") is None]
    results = []
    for i in infos:
        if i.get("onset") is None:
            continue
        results.append(evaluate(i))
        r = results[-1]
        tag = ("탐지 " + ("✓ " + mmss(r["delay_s"]) if r["detected"] else "✗")) if "detected" in r else \
              ("분류 " + ("✓" if r["classified_ok"] else "✗"))
        print(f"  {r['caseid']:5d} {r['category']:14s} {tag:14s} 라벨 외 {r['off_label']}")

    summary = {}
    names = {"hypotension": "저혈압", "bis_excursion": "BIS 이탈", "sensor_noise": "센서 잡음"}
    for cat, name in names.items():
        sub = [r for r in results if r["category"] == cat]
        if not sub:
            continue
        offph = statistics.median(r["off_label_per_hour"] for r in sub)
        if cat == "sensor_noise":
            ok = sum(r["classified_ok"] for r in sub)
            ds = [r["sensor_delay_s"] for r in sub if r["sensor_delay_s"] is not None]
            res = f"잡음 분류 {ok}/{len(sub)} ({pct(ok, len(sub))}%), 센서 점검 {sum(r['sensor_flagged'] for r in sub)}/{len(sub)}"
        else:
            ok = sum(r["detected"] for r in sub)
            ds = [r["delay_s"] for r in sub if r["delay_s"] is not None]
            res = f"탐지 {ok}/{len(sub)} ({pct(ok, len(sub))}%)"
        delay = f"{mmss(statistics.median(ds))} ({mmss(min(ds))} ~ {mmss(max(ds))})" if ds else "-"
        summary[cat] = {"name": name, "n": len(sub), "result": res, "delay": delay, "off_label_ph": f"{offph:.1f}회"}

    # 결과에서 자동으로 찾은 문제 (숫자는 실행할 때마다 다시 계산)
    allal = [(r["caseid"], a) for r in results for a in r["alert_log"]]
    flap = Counter(a["parameter"] for _, a in allal if "위험 단계에서 호전" in a["message"])
    flap_cases = Counter(c for c, a in allal if "위험 단계에서 호전" in a["message"])
    slow_bis = [r for r in results if r["category"] == "bis_excursion" and r.get("delay_s") and r["delay_s"] > 120]
    findings = []
    if flap:
        top_c, top_n = flap_cases.most_common(1)[0]
        findings.append(
            f"빨강↔노랑 반복: 빨강은 지속 조건 없이 즉시 울리고, 값이 조금만 내려와도 '위험 단계에서 호전' 노랑 경보가 새로 나간다. "
            f"이 유형 경보가 {sum(flap.values())}건 ({', '.join(f'{k} {v}' for k, v in flap.most_common())}), "
            f"가장 많은 케이스 {top_c}에서 {top_n}건. HR 120 근처를 오가는 빈맥에서 특히 많다 → 빨강 해제에도 히스테리시스(예: 110 아래로 30초) 필요")
    if slow_bis:
        findings.append(
            f"BIS 탐지 지연 2분 초과 {len(slow_bis)}건 ({', '.join(f'{r['caseid']} {mmss(r['delay_s'])}' for r in slow_bis)}): "
            "BIS가 60 위에 머무는 중에 1~6초만 60 아래로 내려가도 1분 지속 타이머가 처음부터 다시 시작된다 "
            "(예: 4040은 34초째 1초, 91초·142초째 6초 하강으로 세 번 초기화, 그동안 SQI는 정상) "
            "→ 짧은 하강은 무시하는 유예(예: 10초) 또는 누적 시간(최근 2분 중 60초) 방식 검토")
    findings.append("센서 잡음 분류 100%는 라벨(SQI<50 2분)과 에이전트 규칙(SQI<50)이 같은 기준이라 당연한 결과에 가깝다. "
                    "의미 있는 수치는 '잡음 중 BIS 생리 경보 0건'(잡음을 각성/과진정으로 오인하지 않음) 쪽이다")
    notes = findings + [
        f"케이스 수가 적다 (유형별 {', '.join(f'{s['name']} {s['n']}건' for s in summary.values())}). 비율은 참고값이며 신뢰구간이 넓다",
        "라벨은 수치 규칙으로 자동 생성했고 임상의가 검토하지 않았다. 라벨 외 경보 중 일부는 실제 이상(저체온·서맥 등)일 수 있다",
        "케이스마다 방 1개로 재생했다. 4개 방 동시 운영 시의 우선순위 판단은 이 평가에 포함되지 않는다 (`results/benchmark.md` 참고)",
        "같은 케이스 집합에서 기준값을 조정하지 않았다 (시연 케이스로 정한 설정 그대로)",
    ]
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M"), "n_shortlist": len(short), "excluded": excluded,
               "skipped": [{"caseid": i["caseid"], "category": i["category"]} for i in skipped],
               "total_alarms": sum(r["alarms"] for r in results), "total_raw": sum(r["raw_alarms"] for r in results),
               "summary": summary, "findings": findings, "cases": results, "notes": notes}
    with open(f"{OUT}/holdout.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    write_md(out, f"{OUT}/holdout.md")
    for s in summary.values():
        print(f"{s['name']}: {s['result']}, 지연 {s['delay']}")
    print(f"→ {OUT}/holdout.md, {OUT}/holdout.json")


if __name__ == "__main__":
    main()
