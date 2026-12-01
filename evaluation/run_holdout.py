"""홀드아웃 평가: 시연·예비에 쓰지 않은 사건으로 탐지율·지연·잡음 분류·라벨 외 경보를 측정 (CI에서는 실행하지 않음).

실행 (저장소 최상위에서, 인터넷 필요, requirements.txt 설치):
    python evaluation/run_holdout.py              → VitalDB에서 받아 eval_cache/에 저장 후 평가
    python evaluation/run_holdout.py --offline    → eval_cache/에 받아 둔 것만으로 평가
결과: results/holdout.md, results/holdout.json

대상: data/events_shortlist.csv에서 시연·예비 케이스(2421, 3763, 2680, 3680, 6185, 287)를 뺀 사건.
  shortlist의 hypo_at·bis_at·noise_at은 '수술 시작(opstart) + 600초'부터 센 분(반올림)이다
  (data/scripts/2b_screen_events.py). 정확한 시작 초는 받은 데이터에 같은 D-06 규칙을 다시 적용해 구한다.
정답 라벨 (D-06): 저혈압 = MAP 60 미만 5분 이상 / BIS 이탈 = BIS 65 이상 3분 이상 / 잡음 = SQI 50 미만 2분 이상
재생: 사건 앞 15분 ~ 뒤 25분의 1Hz 수치와 EEG1(128Hz)만 받아, demo/와 같은 형식으로 eval_cache/에 저장한 뒤
  replay/replayer.py(CaseReplayer, 10초 값 유지)와 data/real_replayer.py(get_vitals → core/models.py 변환)를 그대로 쓴다.

수치가 나빠도 그대로 보고한다. 결과를 좋게 만들려고 기준·라벨·탐지 구간을 바꾸지 않는다.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import logging
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.real_replayer import RealCaseReplayer  # noqa: E402
from evaluation.common import (  # noqa: E402
    DETECT_AFTER_S, DETECT_BEFORE_S, first_alarm_in_window, first_sensor_in_window, median, mmss,
    raw_baseline, red_in_window, replay_agents, resets_between,
)

SHORT_RETURN_S = 10   # 정상 범위에 이 시간(초) 이하만 머물렀다가 다시 벗어난 초기화를 '짧은 복귀'로 표시
from replay.replayer import FS, CaseReplayer  # noqa: E402

EXCLUDED = {2421, 3763, 2680, 3680, 6185, 287}   # 시연(OR-1~4)·예비 케이스
PRE_S, POST_S = 900, 1500                          # 사건 앞 15분, 뒤 25분
CLIP_PRE = 10                                      # 앞쪽 여유(초): 10초 값 유지 계산용 (7_make_demo_clips.py와 같음)
SCREEN_OFFSET_S = 600                              # 2b 스크리닝은 opstart + 600초부터 셈

EVENT_TYPES = {
    "hypo": {"at": "hypo_at", "len": "hypo_len", "param": "map", "label": "저혈압 (MAP 60 미만 5분 이상)"},
    "bis": {"at": "bis_at", "len": "bis_len", "param": "bis", "label": "BIS 이탈 (BIS 65 이상 3분 이상)"},
    "noise": {"at": "noise_at", "len": "noise_len", "param": "bis", "label": "잡음 (SQI 50 미만 2분 이상)"},
}
SCREEN_TRACKS = {"bis": "BIS/BIS", "sqi": "BIS/SQI", "map": "Solar8000/ART_MBP"}


def load_script(rel_path: str):
    """data/scripts/의 숫자로 시작하는 스크립트를 모듈로 불러옴 (기존 코드 재사용)."""
    path = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── 대상 사건 ─────────────────────────────────────────────────

def load_events(path: Path = ROOT / "data" / "events_shortlist.csv") -> Tuple[List[dict], List[dict]]:
    """(평가 대상 사건, 제외된 행) 목록."""
    targets, skipped = [], []
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cid = int(row["caseid"])
            found = False
            for etype, spec in EVENT_TYPES.items():
                if row.get(spec["at"]) in (None, ""):
                    continue
                found = True
                ev = {"caseid": cid, "type": etype, "at_min": float(row[spec["at"]]),
                      "len_s": int(float(row[spec["len"]] or 0)), "category": row.get("category", "")}
                (skipped if cid in EXCLUDED else targets).append(
                    ev if cid not in EXCLUDED else {**ev, "reason": "시연·예비 케이스"})
            if not found:
                skipped.append({"caseid": cid, "type": None, "category": row.get("category", ""),
                                "reason": "시연·예비 케이스" if cid in EXCLUDED else "표시된 사건 없음"})
    return targets, skipped


# ── 정확한 사건 시작 초 (D-06 규칙 재적용) ─────────────────────

def screen_onset(etype: str, screen: Dict[str, np.ndarray], opstart: float, opend: float, at_min: float,
                 runs_mod) -> Tuple[int, int, str]:
    """2b_screen_events.py와 같은 전처리·규칙으로 첫 사건을 다시 찾아 (케이스 기준 시작 초, 길이, 메모)를 돌려줌."""
    import pandas as pd

    a, b = int(opstart) + SCREEN_OFFSET_S, int(opend) - SCREEN_OFFSET_S
    fallback = (a + int(round(at_min * 60)), 0, "분 단위 시각 사용 (재계산 실패)")
    if b <= a:
        return fallback
    seg = {k: pd.Series(v[a:b]).ffill().values for k, v in screen.items()}
    s, length = None, 0
    if etype == "hypo":
        mbp = seg["map"]
        art_bad = (mbp < 20) | (mbp > 200) | np.isnan(mbp)
        m = np.where(art_bad, np.nan, mbp)
        s, length = runs_mod.first_event(m, m < 60, lambda x: x >= 80, 300, 900)
    elif etype == "bis":
        bis = seg["bis"]
        s, length = runs_mod.first_event(bis, bis >= 65, lambda x: x <= 55, 180, 1200)
    elif etype == "noise":
        sqi = seg["sqi"]
        n = [x for x in runs_mod.runs(sqi < 50, 120) if 900 < x[0] < len(sqi) - 900]
        if n:
            s, length = n[0]
    if s is None:
        return fallback
    if round(s / 60) != round(at_min):
        return (fallback[0], 0, f"분 단위 시각 사용 (재계산 {round(s / 60)}분 ≠ 목록 {at_min:g}분)")
    return a + int(s), int(length), "D-06 규칙으로 시작 초 재확인"


# ── 데이터 받기·저장 ──────────────────────────────────────────

def vitaldb_case_table() -> Dict[int, Tuple[float, float]]:
    """VitalDB 케이스 정보에서 caseid → (opstart, opend). 1_build_candidates.py와 같은 출처."""
    import pandas as pd
    c = pd.read_csv("https://api.vitaldb.net/cases", compression="gzip")
    return {int(r.caseid): (float(r.opstart), float(r.opend)) for r in c.itertuples()}


def vitaldb_fetch(caseid: int, num_tracks: Dict[str, str]) -> Tuple[np.ndarray, List[str], Optional[np.ndarray]]:
    """케이스 전체의 1Hz 수치 트랙과 EEG1(128Hz)을 받음 (6_download_cases.py와 같은 트랙 이름)."""
    import vitaldb
    cols = list(num_tracks)
    num = vitaldb.load_case(caseid, list(num_tracks.values()), 1).astype(np.float32)
    eeg = vitaldb.load_case(caseid, ["BIS/EEG1_WAV"], 1 / FS["eeg"])
    eeg1 = None if eeg is None or len(eeg) == 0 else eeg[:, 0].astype(np.float32)
    return num, cols, eeg1


def save_clip(cache_dir: Path, caseid: int, onset_abs: int, num: np.ndarray, cols: List[str],
              eeg1: Optional[np.ndarray], meta_extra: dict) -> Tuple[Path, int, int]:
    """사건 앞 15분 ~ 뒤 25분을 demo/와 같은 npz 형식으로 저장. (폴더, clip 시작 초, 길이)."""
    start = max(CLIP_PRE, onset_abs - PRE_S)
    stop = min(len(num), onset_abs + POST_S)
    lo = start - CLIP_PRE
    meta = {"caseid": caseid, "clip_start_s": int(start), "clip_pre_s": CLIP_PRE,
            "clip_duration_s": int(stop - start), "num_cols": cols, "onset_abs_s": int(onset_abs),
            "source": "VitalDB (https://vitaldb.net)", **meta_extra}
    arrays = {"meta": np.array(json.dumps(meta, ensure_ascii=False)), "num": num[lo:stop]}
    if eeg1 is not None:
        arrays["eeg__eeg1"] = eeg1[lo * FS["eeg"]:stop * FS["eeg"]]
    cache_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache_dir / f"case_{caseid}_demo.npz", **arrays)
    return cache_dir, int(start), int(stop - start)


def clip_dir_for(cache_root: Path, ev: dict) -> Path:
    return cache_root / f"{ev['caseid']}_{ev['type']}"


def prepare_clip(ev: dict, cache_root: Path, case_table: Optional[Dict[int, Tuple[float, float]]],
                 fetch: Callable, num_tracks: Dict[str, str], runs_mod, offline: bool) -> dict:
    """사건 하나의 clip을 준비 (캐시에 있으면 재사용). 실패하면 'reason'을 담아 돌려줌."""
    d = clip_dir_for(cache_root, ev)
    f = d / f"case_{ev['caseid']}_demo.npz"
    if f.exists():
        meta = json.loads(str(np.load(f)["meta"]))
        return {**ev, "clip_dir": str(d), "clip_start_s": meta["clip_start_s"], "onset_abs_s": meta["onset_abs_s"],
                "onset_note": meta.get("onset_note", ""), "event_len_s": meta.get("event_len_s", ev["len_s"])}
    if offline:
        return {**ev, "reason": "캐시 없음 (--offline)"}
    if case_table is None or ev["caseid"] not in case_table:
        return {**ev, "reason": "VitalDB 케이스 정보(opstart) 없음"}
    opstart, opend = case_table[ev["caseid"]]
    try:
        num, cols, eeg1 = fetch(ev["caseid"], num_tracks)
    except Exception as e:  # 네트워크·서버 오류는 숨기지 않고 사유로 남김
        return {**ev, "reason": f"다운로드 실패: {type(e).__name__}: {str(e)[:80]}"}
    if num is None or len(num) == 0:
        return {**ev, "reason": "다운로드 결과 없음"}
    try:
        screen = {k: num[:, cols.index(k)].astype(np.float64) for k in SCREEN_TRACKS if k in cols}
        onset_abs, length, note = screen_onset(ev["type"], screen, opstart, opend, ev["at_min"], runs_mod)
        if eeg1 is None:
            note += " / EEG1 없음"
        _, start, n = save_clip(d, ev["caseid"], onset_abs, num, cols, eeg1,
                                {"event_type": ev["type"], "onset_note": note, "event_len_s": length or ev["len_s"]})
    except Exception as e:  # 한 케이스 오류로 전체 평가가 멈추지 않게 사유로 남김
        return {**ev, "reason": f"준비 오류: {type(e).__name__}: {str(e)[:80]}"}
    return {**ev, "clip_dir": str(d), "clip_start_s": start, "onset_abs_s": onset_abs, "onset_note": note,
            "event_len_s": length or ev["len_s"]}


# ── 평가 ──────────────────────────────────────────────────────

def clip_vitals(clip: dict):
    """CaseReplayer(10초 값 유지)와 RealCaseReplayer.get_vitals(core/models.py 변환)를 그대로 사용."""
    cr = CaseReplayer(clip["caseid"], clip["clip_start_s"], f"case{clip['caseid']}",
                      data_dir=clip["clip_dir"], duration=None, clip_dir=clip["clip_dir"])
    rp = RealCaseReplayer()
    rp.rooms = {1: cr}
    rp._max_ticks = cr.length
    return rp.get_vitals, cr.length


def on_label_params(etype: str) -> Tuple[str, ...]:
    return {"hypo": ("map", "map_cum"), "bis": ("bis",), "noise": ()}[etype]


def judge(etype: str, onset: float, event_len: int, episodes, sensor_alerts, n_ticks: int) -> dict:
    """사건 하나의 판정 (네트워크 없이 테스트 가능한 순수 함수)."""
    param = EVENT_TYPES[etype]["param"]
    out: Dict[str, object] = {}
    if etype in ("hypo", "bis"):
        ep = first_alarm_in_window(episodes, 1, param, onset)
        out.update(detected=ep is not None,
                   delay_s=(ep.start - onset) if ep else None,
                   already_on=bool(ep and ep.start < onset - DETECT_BEFORE_S),
                   first_level=ep.first_level if ep else None,
                   reached_red=bool(ep and ep.reached_red))
    else:
        st = first_sensor_in_window(sensor_alerts, 1, "bis", onset)
        red_lo, red_hi = onset - DETECT_BEFORE_S, onset + max(event_len, 0) + 60
        red = red_in_window(episodes, 1, "bis", red_lo, red_hi)
        red_eps = [ep for ep in episodes if ep.room_id == 1 and ep.parameter == "bis" and ep.reached_red
                   and ep.red_at is not None and red_lo <= ep.red_at <= red_hi]
        out.update(sensor_classified=st is not None, sensor_delay_s=(st - onset) if st is not None else None,
                   bis_red=red, noise_ok=(st is not None) and not red,
                   bis_red_detail=[{"start_rel_s": ep.start - onset, "red_rel_s": ep.red_at - onset,
                                    "first_level": ep.first_level,
                                    "end_rel_s": (ep.end - onset) if ep.end is not None else None}
                                   for ep in red_eps])
    lo, hi = onset - DETECT_BEFORE_S, onset + max(event_len, 0) + DETECT_AFTER_S
    labeled = on_label_params(etype)
    off = [ep for ep in episodes if not (ep.parameter in labeled and lo <= ep.start <= hi)
           and not (ep.parameter in labeled and ep.start < lo and (ep.end is None or ep.end >= lo))]
    hours = n_ticks / 3600.0
    out.update(off_label_alarms=len(off), hours=round(hours, 4),
               off_label_by_param={p: sum(1 for ep in off if ep.parameter == p) for p in sorted({e.parameter for e in off})})
    return out


def evaluate_clip(clip: dict) -> dict:
    get_vitals, n = clip_vitals(clip)
    onset = float(clip["onset_abs_s"] - clip["clip_start_s"])
    sys_res = replay_agents(get_vitals, [1], n)
    raw = raw_baseline(get_vitals, [1], n)
    res = judge(clip["type"], onset, int(clip.get("event_len_s") or clip["len_s"]), sys_res.episodes,
                sys_res.sensor_alerts, n)
    raw_j = judge(clip["type"], onset, int(clip.get("event_len_s") or clip["len_s"]), raw, [], n)
    res["raw_off_label_alarms"] = raw_j["off_label_alarms"]
    res["raw_alarms_total"] = len(raw)
    res["alarms_total"] = len(sys_res.episodes)
    res["alert_events"] = sys_res.alert_events
    lc: Dict[str, int] = {}
    for ep in sys_res.episodes:
        if ep.level_changes:
            lc[ep.parameter] = lc.get(ep.parameter, 0) + ep.level_changes
    res["level_changes_by_param"] = dict(sorted(lc.items()))
    res["resets_before_alarm"] = resets_before_alarm(clip["type"], onset, res, sys_res.timer_resets)
    return res


def resets_before_alarm(etype: str, onset: float, res: dict, timer_resets) -> Optional[List[dict]]:
    """탐지된 저혈압·BIS 사건에서 사건 시작 60초 전 ~ 첫 경보 사이의 노랑 타이머 초기화 목록."""
    if etype not in ("hypo", "bis") or not res.get("detected") or res.get("already_on"):
        return None
    alarm_t = onset + res["delay_s"]
    return [{"t_rel_s": x.t - onset, "out_s": x.out_s, "back_s": x.back_s, "cause": x.cause}
            for x in resets_between(timer_resets, 1, EVENT_TYPES[etype]["param"], onset - DETECT_BEFORE_S, alarm_t)]


def aggregate(rows: List[dict]) -> dict:
    """사건 유형별 탐지율·지연 중앙값, 잡음 분류율, 라벨 외 경보(시간당)."""
    ok = [r for r in rows if "result" in r]
    summary: Dict[str, object] = {"evaluated": len(ok), "excluded": len(rows) - len(ok), "by_type": {}}
    for etype in EVENT_TYPES:
        rs = [r["result"] for r in ok if r["type"] == etype]
        item: Dict[str, object] = {"n": len(rs)}
        if etype in ("hypo", "bis"):
            det = [x for x in rs if x["detected"]]
            delays = [x["delay_s"] for x in det if x["delay_s"] is not None]
            item.update(detected=len(det), detection_rate=round(len(det) / len(rs), 3) if rs else None,
                        median_delay_s=median(delays), early_warnings=sum(1 for d in delays if d < 0),
                        reached_red=sum(1 for x in det if x["reached_red"]))
        else:
            item.update(sensor_classified=sum(1 for x in rs if x["sensor_classified"]),
                        noise_ok=sum(1 for x in rs if x["noise_ok"]),
                        noise_ok_rate=round(sum(1 for x in rs if x["noise_ok"]) / len(rs), 3) if rs else None,
                        bis_red=sum(1 for x in rs if x["bis_red"]),
                        median_sensor_delay_s=median([x["sensor_delay_s"] for x in rs if x["sensor_delay_s"] is not None]))
        summary["by_type"][etype] = item
    hours = sum(r["result"]["hours"] for r in ok)
    off = sum(r["result"]["off_label_alarms"] for r in ok)
    raw_off = sum(r["result"]["raw_off_label_alarms"] for r in ok)
    by_param: Dict[str, int] = {}
    for r in ok:
        for p, c in r["result"]["off_label_by_param"].items():
            by_param[p] = by_param.get(p, 0) + c
    level_changes: Dict[str, int] = {}
    for r in ok:
        for p, c in r["result"].get("level_changes_by_param", {}).items():
            level_changes[p] = level_changes.get(p, 0) + c
    summary.update(total_hours=round(hours, 2), off_label_alarms=off,
                   off_label_per_hour=round(off / hours, 2) if hours else None,
                   raw_off_label_per_hour=round(raw_off / hours, 2) if hours else None,
                   off_label_by_param=by_param,
                   alarms_total=sum(r["result"]["alarms_total"] for r in ok),
                   alert_events_total=sum(r["result"].get("alert_events", 0) for r in ok),
                   level_changes_by_param=dict(sorted(level_changes.items())))
    return summary


# ── 보고서 ─────────────────────────────────────────────────────

def render_markdown(report: dict) -> str:
    s, rows = report["summary"], report["cases"]
    L = ["# 홀드아웃 평가 결과", "",
         "> 자동 생성 파일입니다. 다시 만들기: `python evaluation/run_holdout.py` (인터넷 필요, CI 제외)  ",
         f"> 실행: {report['run']['measured_at']}, Python {report['run']['python']}  ",
         "> 대상: `data/events_shortlist.csv`에서 시연·예비 케이스(2421, 3763, 2680, 3680, 6185, 287)를 뺀 사건. "
         "결과가 나빠도 기준·라벨을 바꾸지 않고 그대로 적습니다.", "",
         "## 요약", "",
         f"평가 {s['evaluated']}건, 제외 {s['excluded']}건 (제외 사유는 아래 표). "
         f"탐지 = 사건 시작 {-DETECT_BEFORE_S}초 ~ +{DETECT_AFTER_S}초 안에 해당 지표 경보. 지연이 음수면 사건 정의보다 먼저 경고.", "",
         "| 사건 유형 (D-06 라벨) | 평가 | 결과 | 지연 중앙값 |", "|---|---:|---|---:|"]
    for etype, spec in EVENT_TYPES.items():
        x = s["by_type"][etype]
        if not x["n"]:
            L.append(f"| {spec['label']} | 0 | - | - |")
            continue
        if etype in ("hypo", "bis"):
            res = (f"탐지 {x['detected']}/{x['n']} ({100 * x['detection_rate']:.0f}%), 먼저 경고 {x['early_warnings']}건, "
                   f"빨강까지 {x['reached_red']}건")
            delay = mmss(x["median_delay_s"])
        else:
            res = (f"빨강 없이 센서 점검으로 분류 {x['noise_ok']}/{x['n']} ({100 * x['noise_ok_rate']:.0f}%), "
                   f"BIS 빨강 {x['bis_red']}건")
            delay = mmss(x["median_sensor_delay_s"])
        L.append(f"| {spec['label']} | {x['n']} | {res} | {delay} |")
    L += ["",
          f"라벨 외 경보: 총 {s['off_label_alarms']}건 / {s['total_hours']}시간 = **시간당 {s['off_label_per_hour']}건** "
          f"(같은 구간 원시 기준은 시간당 {s['raw_off_label_per_hour']}건). 지표별: "
          + (", ".join(f"{p} {c}" for p, c in sorted(s["off_label_by_param"].items())) or "없음") + ".",
          "",
          "- 라벨 외 경보는 '가짜 경보'와 같지 않습니다. D-06 라벨은 케이스마다 사건 1개만 표시하므로, "
          "실제 다른 이상(체온·심박 등)에 대한 정당한 경보도 여기에 들어갑니다.",
          "- 잡음 사건의 'BIS 빨강'은 사건 시작 60초 전부터 사건 끝 60초 후까지의 BIS 빨강 경보입니다.", ""]
    L += render_level_and_resets(s, rows)
    L += ["## 케이스별 결과", "",
          "| caseid | 유형 | 사건 시작 (수술 시작+600초 기준 분) | 결과 | 지연 | 라벨 외 경보 | 비고 |",
          "|---:|---|---:|---|---:|---:|---|"]
    for r in rows:
        if "result" not in r:
            L.append(f"| {r['caseid']} | {r['type'] or '-'} | {r.get('at_min', '-')} | 제외 | - | - | {r['reason']} |")
            continue
        x = r["result"]
        if r["type"] in ("hypo", "bis"):
            res = (f"탐지 ({x['first_level']}{', 빨강까지' if x['reached_red'] else ''})" if x["detected"] else "미탐지")
            if x.get("already_on"):
                res += ", 구간 전부터 경보 중"
            delay = mmss(x["delay_s"])
        else:
            res = ("센서 점검 분류" if x["sensor_classified"] else "분류 안 됨") + (", BIS 빨강" if x["bis_red"] else "")
            delay = mmss(x["sensor_delay_s"])
        L.append(f"| {r['caseid']} | {r['type']} | {r['at_min']:g} | {res} | {delay} | {x['off_label_alarms']} | "
                 f"{r.get('onset_note', '')} |")
    L.append("")
    return "\n".join(L)


def render_level_and_resets(s: dict, rows: List[dict]) -> List[str]:
    """단계 교체 수와 탐지 전 노랑 타이머 초기화 (PR #16에서 제기된 두 현상을 같은 정의로 다시 측정)."""
    L = ["## 단계 교체와 탐지 전 타이머 초기화", ""]
    if "alert_events_total" not in s:
        return L + ["(이 항목이 없는 예전 결과입니다. `python evaluation/run_holdout.py --offline`으로 다시 만드세요.)", ""]
    lc = s["level_changes_by_param"]
    L += [f"- 경보 사건 {s['alarms_total']}건, ALERT 이벤트 {s['alert_events_total']}건 "
          f"(차이 {s['alert_events_total'] - s['alarms_total']}건 = 같은 사건 안 노랑↔빨강 단계 교체). "
          "지표별 단계 교체: " + (", ".join(f"{p} {c}" for p, c in lc.items()) or "없음") + ".",
          f"- 탐지 전 타이머 초기화: 노랑 조건이 지속시간(1분)을 채우기 전에 값이 정상 범위로 돌아와 타이머가 "
          f"처음부터 다시 시작된 횟수 (사건 시작 60초 전 ~ 첫 경보). '짧은 복귀' = 정상 범위에 {SHORT_RETURN_S}초 이하만 머문 경우.",
          "", "| caseid | 유형 | 지연 | 탐지 전 초기화 | 짧은 복귀 | 정상 범위에 머문 시간(초) |", "|---:|---|---:|---:|---:|---|"]
    for r in rows:
        x = r.get("result")
        if not x or r["type"] not in ("hypo", "bis") or x.get("resets_before_alarm") is None:
            continue
        rs = x["resets_before_alarm"]
        backs = [b["back_s"] for b in rs if b["back_s"] is not None]
        short = sum(1 for b in backs if b <= SHORT_RETURN_S)
        L.append(f"| {r['caseid']} | {r['type']} | {mmss(x['delay_s'])} | {len(rs)} | {short} | "
                 f"{', '.join(f'{b:g}' for b in backs) or '-'} |")
    reds = [(r["caseid"], d) for r in rows if r.get("result") and r["type"] == "noise"
            for d in r["result"].get("bis_red_detail") or []]
    if reds:
        L += ["", "잡음 사건 중 BIS 빨강 (사건 시작 기준 초): " + "; ".join(
            f"{cid}: 경보 시작 {mmss(d['start_rel_s'])}({d['first_level']}), 빨강 {mmss(d['red_rel_s'])}, "
            f"해제 {mmss(d['end_rel_s'])}" for cid, d in reds) + "."]
    L.append("")
    return L


def main() -> int:
    ap = argparse.ArgumentParser(description="홀드아웃 평가 (CI 제외)")
    ap.add_argument("--offline", action="store_true", help="eval_cache/에 받아 둔 데이터만 사용")
    ap.add_argument("--cache", default=str(ROOT / "eval_cache"))
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--workers", type=int, default=4, help="동시 다운로드 수")
    ap.add_argument("--limit", type=int, default=0, help="앞에서부터 N건만 (시험 실행용)")
    args = ap.parse_args()
    logging.disable(logging.WARNING)

    targets, skipped = load_events()
    if args.limit:
        targets = targets[:args.limit]
    cache_root = Path(args.cache)
    runs_mod = load_script("data/scripts/2b_screen_events.py") if not args.offline else None
    num_tracks = load_script("data/scripts/6_download_cases.py").NUM if not args.offline else {}
    case_table = None
    if not args.offline:
        try:
            case_table = vitaldb_case_table()
        except Exception as e:
            print(f"VitalDB 케이스 정보를 받지 못함: {e}")

    def prep(ev):
        print(f"  준비: case {ev['caseid']} {ev['type']}", flush=True)
        return prepare_clip(ev, cache_root, case_table, vitaldb_fetch, num_tracks, runs_mod, args.offline)

    with ThreadPoolExecutor(max(1, args.workers)) as ex:
        clips = list(ex.map(prep, targets))

    rows: List[dict] = []
    for clip in clips:
        if "reason" in clip:
            rows.append(clip)
            continue
        try:
            rows.append({**clip, "result": evaluate_clip(clip)})
        except Exception as e:
            traceback.print_exc()
            rows.append({**clip, "reason": f"평가 오류: {type(e).__name__}: {str(e)[:80]}"})
    rows.sort(key=lambda r: (list(EVENT_TYPES).index(r["type"]), r["caseid"]))
    for sk in skipped:
        rows.append({**sk, "at_min": sk.get("at_min", "-")})

    report = {"run": {"measured_at": time.strftime("%Y-%m-%d %H:%M:%S"), "python": sys.version.split()[0],
                      "window_s": [-PRE_S, POST_S], "detection_window_s": [-DETECT_BEFORE_S, DETECT_AFTER_S]},
              "summary": aggregate([r for r in rows if r.get("type") and r.get("reason") != "시연·예비 케이스"]),
              "cases": [{k: v for k, v in r.items() if k != "clip_dir"} for r in rows]}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "holdout.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "holdout.md").write_text(render_markdown(report), encoding="utf-8")
    s = report["summary"]
    print(f"평가 {s['evaluated']}건, 제외 {s['excluded']}건 → {out / 'holdout.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
