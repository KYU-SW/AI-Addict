"""Review protocol statistics and episode boundaries."""

import pytest

from evaluation.common import Episode
from evaluation.review_metrics import kappa, matches, wilson
from evaluation.score_review import score


def test_binary_agreement():
    assert kappa([['real', 'real'], ['artifact', 'artifact'], ['real', 'artifact']]) == pytest.approx(0.4)
    assert kappa([['real', 'real', 'real'], ['artifact', 'artifact', 'artifact']]) == 1
    assert kappa([['uncertain', 'uncertain']]) is None


def test_wilson_interval():
    assert wilson(5, 10) == pytest.approx([0.236593, 0.763407], abs=1e-6)
    assert wilson(0, 0) is None


def test_matching_requires_overlap_same_room_and_parameter():
    left = Episode(1, 'hr', 10, 'yellow', end=15)
    assert matches(left, Episode(1, 'hr', 14, 'red'), 20)
    assert not matches(left, Episode(1, 'hr', 15, 'red'), 20)
    assert not matches(left, Episode(2, 'hr', 14, 'red'), 20)
    assert not matches(left, Episode(1, 'map', 14, 'red'), 20)


def test_pending_does_not_open_key(tmp_path):
    for i in (1, 2):
        (tmp_path / f'sheet_{i}.csv').write_text('id,판정,메모\nR001,,\n', encoding='utf-8')
    assert score(tmp_path) == {'status': '판독 대기'}
