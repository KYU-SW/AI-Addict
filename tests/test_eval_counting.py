"""평가 도구의 측정 정의 테스트 (evaluation/common.py).

- 단계 교체: 같은 경보 사건 안의 노랑↔빨강 교체는 사건 수에 넣지 않고 level_changes로 따로 센다.
- 노랑 타이머 초기화: 지속시간(1분)을 채우기 전에 정상 범위로 돌아오면 타이머가 처음부터 다시 시작된다.
  측정 코드는 감시 에이전트 상태를 읽기만 하고 판정 규칙은 바꾸지 않는다.
"""

from __future__ import annotations

from core.models import VitalSigns
from evaluation.common import raw_baseline, replay_agents, resets_between


def series(n: int, **spans):
    """1초 단위 생체신호. 기본은 모두 정상, spans={'bis': [(시작, 끝, 값)], ...}로 일부만 바꿈."""
    base = {"map": 85.0, "hr": 70.0, "spo2": 99.0, "bis": 50.0, "sqi": 90.0, "etco2": 36.0, "bt": 36.6}
    rows = []
    for t in range(n):
        v = dict(base)
        for k, lst in spans.items():
            for s, e, val in lst:
                if s <= t < e:
                    v[k] = val
        rows.append(v)

    def get_vitals(room_id, t):
        return VitalSigns(room_id=room_id, timestamp=float(t), **rows[t]) if t < n else None
    return get_vitals


def test_level_changes_counted_separately_from_episodes():
    # HR 125(빨강) 20초 → 110(노랑) 20초 → 125(빨강) 20초 → 정상: 사건 1회, 단계 교체 2회, ALERT 이벤트 3회
    gv = series(200, hr=[(10, 30, 125.0), (30, 50, 110.0), (50, 70, 125.0)])
    res = replay_agents(gv, [1], 200, with_supervisor=False)
    hr = [ep for ep in res.episodes if ep.parameter == "hr"]
    assert len(hr) == 1
    assert hr[0].level_changes == 2 and hr[0].first_level == "red"
    assert res.alert_events == len(res.episodes) + sum(ep.level_changes for ep in res.episodes) == 3

    raw = [ep for ep in raw_baseline(gv, [1], 200) if ep.parameter == "hr"]
    assert len(raw) == 1 and raw[0].level_changes == 2


def test_short_return_to_range_restarts_yellow_timer():
    # BIS 65가 40초 → 정상 3초 → 다시 65가 계속: 타이머가 처음부터 다시 시작돼 경보는 43+60=103초에 나옴
    gv = series(200, bis=[(0, 40, 65.0), (43, 200, 65.0)])
    res = replay_agents(gv, [1], 200, with_supervisor=False)
    bis = [ep for ep in res.episodes if ep.parameter == "bis"]
    assert [ep.start for ep in bis] == [103.0]
    resets = resets_between(res.timer_resets, 1, "bis", 0, 103)
    assert len(resets) == 1
    r = resets[0]
    assert (r.t, r.out_s, r.back_s, r.cause) == (40.0, 40.0, 3.0, "normal")


def test_alarm_clear_is_not_a_timer_reset():
    # 노랑 경보가 난 뒤의 정상 회복(경보 해제)은 타이머 초기화로 세지 않음
    gv = series(200, bis=[(0, 90, 65.0)])
    res = replay_agents(gv, [1], 200, with_supervisor=False)
    assert [ep.start for ep in res.episodes if ep.parameter == "bis"] == [60.0]
    assert resets_between(res.timer_resets, 1, "bis", 0, 200) == []
