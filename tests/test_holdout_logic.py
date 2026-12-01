"""홀드아웃 평가(evaluation/run_holdout.py)의 판정 로직 테스트 — 네트워크 없이 가짜 케이스로 확인.

실제 홀드아웃 평가는 VitalDB 다운로드가 필요해 CI에서 돌리지 않는다. 여기서는
대상 사건 고르기, D-06 규칙으로 시작 초 다시 찾기, clip 저장 → 재생 → 판정 → 요약까지의 흐름만 검증한다.
"""

from __future__ import annotations

import numpy as np
import pytest

from evaluation import run_holdout as ho

OPSTART, OPEND = 1000.0, 1000.0 + 3 * 3600
A = int(OPSTART) + ho.SCREEN_OFFSET_S     # 2b 스크리닝 기준점


@pytest.fixture(scope="module")
def scripts():
    return ho.load_script("data/scripts/2b_screen_events.py"), ho.load_script("data/scripts/6_download_cases.py").NUM


def synthetic_case(num_tracks, n_sec: int, **segments):
    """모든 수치를 정상값으로 채우고 segments={'map': [(시작, 끝, 값)], ...}로 일부 구간만 바꾼 케이스."""
    cols = list(num_tracks)
    normal = {"bis": 45.0, "sqi": 90.0, "map": 85.0, "hr": 70.0, "spo2": 99.0, "etco2": 35.0, "bt": 36.6}
    num = np.full((n_sec, len(cols)), np.nan, dtype=np.float32)
    for c, v in normal.items():
        num[:, cols.index(c)] = v
    for c, spans in segments.items():
        for s, e, v in spans:
            num[s:e, cols.index(c)] = v
    return num, cols


def test_targets_exclude_demo_and_reserve_cases():
    targets, skipped = ho.load_events()
    ids = {t["caseid"] for t in targets}
    assert not ids & ho.EXCLUDED
    counts = {k: sum(1 for t in targets if t["type"] == k) for k in ho.EVENT_TYPES}
    assert counts == {"hypo": 4, "bis": 6, "noise": 16}
    assert {s["caseid"] for s in skipped} >= {2680, 3680, 6185}


def test_screen_onset_recovers_exact_second(scripts):
    runs_mod, num_tracks = scripts
    s = 1500                                    # 스크리닝 구간 기준 1500초(=25분)에 저혈압 시작
    num, cols = synthetic_case(num_tracks, int(OPEND) + 10, map=[(A + s, A + s + 400, 55.0)])
    screen = {k: num[:, cols.index(k)].astype(np.float64) for k in ho.SCREEN_TRACKS}
    onset, length, note = ho.screen_onset("hypo", screen, OPSTART, OPEND, 25.0, runs_mod)
    assert onset == A + s and length == 400 and "재확인" in note
    onset2, _, note2 = ho.screen_onset("hypo", screen, OPSTART, OPEND, 40.0, runs_mod)
    assert onset2 == A + 40 * 60 and "분 단위" in note2, "목록 시각과 다르면 숨기지 않고 분 단위 시각 + 메모"


def run_one(tmp_path, scripts, etype, at_min, segments):
    runs_mod, num_tracks = scripts
    num, cols = synthetic_case(num_tracks, int(OPEND) + 10, **segments)
    ev = {"caseid": 99999, "type": etype, "at_min": at_min, "len_s": 0, "category": "test"}
    clip = ho.prepare_clip(ev, tmp_path, {99999: (OPSTART, OPEND)}, lambda cid, tr: (num, cols, None),
                           num_tracks, runs_mod, offline=False)
    assert "reason" not in clip, clip.get("reason")
    assert clip["onset_abs_s"] - clip["clip_start_s"] == ho.PRE_S
    return {**clip, "result": ho.evaluate_clip(clip)}


def test_hypotension_detected_end_to_end(tmp_path, scripts):
    s = 1500
    row = run_one(tmp_path, scripts, "hypo", 25.0, {"map": [(A + s, A + s + 400, 58.0)]})
    r = row["result"]
    assert r["detected"] and 0 <= r["delay_s"] <= 120
    assert r["off_label_alarms"] == 0
    cached = ho.prepare_clip({k: row[k] for k in ("caseid", "type", "at_min", "len_s", "category")}, tmp_path,
                             None, None, {}, None, offline=True)
    assert cached["onset_abs_s"] == row["onset_abs_s"], "두 번째 실행은 캐시 재사용"


def test_noise_classified_as_sensor_without_red(tmp_path, scripts):
    s = 1500
    row = run_one(tmp_path, scripts, "noise", 25.0, {"sqi": [(A + s, A + s + 150, 20.0)],
                                                     "bis": [(A + s, A + s + 150, 0.0)]})
    r = row["result"]
    assert r["sensor_classified"] and not r["bis_red"] and r["noise_ok"]
    assert r["raw_alarms_total"] >= 1, "원시 기준은 BIS 0을 경보로 셈"


def test_off_label_alarm_counted(tmp_path, scripts):
    s = 1500
    row = run_one(tmp_path, scripts, "hypo", 25.0, {"map": [(A + s, A + s + 400, 58.0)],
                                                    "hr": [(A + s - 600, A + s - 400, 45.0)]})
    r = row["result"]
    assert r["detected"] and r["off_label_alarms"] == 1 and r["off_label_by_param"] == {"hr": 1}


def test_aggregate_and_report(tmp_path, scripts):
    s = 1500
    rows = [run_one(tmp_path / "a", scripts, "hypo", 25.0, {"map": [(A + s, A + s + 400, 58.0)]}),
            run_one(tmp_path / "b", scripts, "noise", 25.0, {"sqi": [(A + s, A + s + 150, 20.0)]}),
            {"caseid": 1, "type": "bis", "at_min": 10.0, "reason": "다운로드 실패: 테스트"}]
    summary = ho.aggregate(rows)
    assert summary["evaluated"] == 2 and summary["excluded"] == 1
    assert summary["by_type"]["hypo"]["detection_rate"] == 1.0
    assert summary["by_type"]["noise"]["noise_ok_rate"] == 1.0
    report = {"run": {"measured_at": "test", "python": "3"}, "summary": summary, "cases": rows}
    md = ho.render_markdown(report)
    assert "제외" in md and "다운로드 실패: 테스트" in md


def test_preparation_errors_become_excluded_rows(tmp_path, scripts):
    runs_mod, num_tracks = scripts
    ev = {"caseid": 99998, "type": "hypo", "at_min": 25.0, "len_s": 0, "category": "test"}

    def broken_fetch(cid, tracks):
        raise ConnectionError("테스트용 네트워크 오류")

    r1 = ho.prepare_clip(ev, tmp_path, {99998: (OPSTART, OPEND)}, broken_fetch, num_tracks, runs_mod, offline=False)
    assert r1["reason"].startswith("다운로드 실패")
    r2 = ho.prepare_clip(ev, tmp_path, {99998: (float("nan"), OPEND)},
                         lambda cid, tr: (*synthetic_case(num_tracks, 100), None), num_tracks, runs_mod, offline=False)
    assert r2["reason"].startswith("준비 오류")
    r3 = ho.prepare_clip(ev, tmp_path, {}, broken_fetch, num_tracks, runs_mod, offline=False)
    assert "opstart" in r3["reason"]
