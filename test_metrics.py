import json

import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from metrics import _auc_samples, drift, holdout, operating_point, reliability, wilson
from simulation import Config, forecast, train


def test_ties_and_bootstrap_pairing():
    y = np.array([1, 1, 0, 0])
    matrix = np.array([[.5, .7, .5, .8], [1, 1, 1, 1], [1, .9, .2, .1]])
    np.testing.assert_allclose(_auc_samples(matrix, 2), [roc_auc_score(y, p) for p in matrix])
    p = matrix[0]
    report = holdout(y, p, p, p, draws=100, seed=123)
    assert report == holdout(y, p, p, p, draws=100, seed=123)
    assert report["bootstrap"]["brierDelta95"] == [0, 0]
    perfect = holdout(y, y, y, y, draws=10)
    assert perfect["calibrated"]["auc95"] == [1, 1]
    assert perfect["calibrated"]["brier95"] == [0, 0]


def test_decile_boundary_and_zero_denominators():
    rows = reliability([1, 1, 0, 0, 1], [0, .1, .3, .3, 1])
    assert [(r["lower"], r["n"], r["events"]) for r in rows] == [
        (0, 1, 1), (.1, 1, 1), (.3, 2, 0), (.9, 1, 1)]
    assert wilson(5, 10) == pytest.approx([.23659309, .76340691])
    assert wilson(0, 1)[0] == 0
    assert wilson(1, 1)[1] == 1
    row = operating_point([1, 1], [.2, .3], .3)
    assert (row["tp"], row["fn"]) == (1, 1)
    assert row["fpr"] is row["fpr95"] is None
    assert operating_point([0, 0], [.2, .1], .3)["precision"] is None


@pytest.mark.parametrize("p", [[np.nan], [-.1], [1.1], [], [0, 1]])
def test_invalid_inputs(p):
    with pytest.raises(ValueError):
        reliability([1], p)


def test_repeated_quantiles_do_not_hide_ordinal_shift():
    ref = [1]*90 + [2]*8 + [3, 4]
    moved = [1]*90 + [4]*10
    assert drift(ref, ref) == 0
    assert drift(ref, moved) > .2
    assert drift([1]*20, [2]*20) > .2
    with pytest.raises(ValueError):
        drift([], ref)


def test_report_and_fit_bounds():
    _, _, _, ref, report = train()
    json.dumps(report, allow_nan=False)
    assert sum(r["n"] for r in report["reliability"]) == 200
    assert sum(r["events"] for r in report["reliability"]) == 60
    point = next(r for r in report["thresholds"] if r["threshold"] == .3)
    for field in ("tp", "fp", "tn", "fn", "positives", "negatives"):
        assert sum(group[field] for group in report["groups"]) == point[field]
    scores = forecast(Config(key="0"*32, months=120, amount=50000))
    assert all(f["outside"] for f in scores["support"][:2])
    for i, feature in enumerate(scores["support"]):
        assert feature["min"] == ref[:,i].min() and feature["max"] == ref[:,i].max()



def test_ordinal_drift_separates_tails_from_training_endpoints():
    reference = [1, 1, 2, 2, 3, 3]
    observed = [0, 1, 2, 3, 4, 4]
    # Below range, three training levels, above range. Smooth each bin by 0.5.
    baseline = np.array([0.5, 2.5, 2.5, 2.5, 0.5]) / 8.5
    current = np.array([1.5, 1.5, 1.5, 1.5, 2.5]) / 8.5
    expected = np.sum((current - baseline) * np.log(current / baseline))
    assert drift(reference, observed) == pytest.approx(expected)
