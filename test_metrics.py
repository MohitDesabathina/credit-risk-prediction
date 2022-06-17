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









