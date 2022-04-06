"""Educational, aggregate holdout diagnostics for a frozen model and split."""

from math import sqrt
from statistics import NormalDist

import numpy as np
from scipy.stats import rankdata
from sklearn.metrics import brier_score_loss, roc_auc_score

Z95 = NormalDist().inv_cdf(0.975)


def _vectors(y: np.ndarray, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    y, p = np.asarray(y), np.asarray(p, dtype=float)
    if (y.ndim != 1 or not y.size or y.shape != p.shape or not np.isin(y, (0, 1)).all()
            or not np.isfinite(p).all() or np.any((p < 0) | (p > 1))):
        raise ValueError("Expected paired binary labels and finite probabilities")
    return y, p


def wilson(events: int, n: int) -> list[float] | None:
    """Two-sided pointwise score interval. An empty denominator is undefined."""
    if not 0 <= events <= n:
        raise ValueError("Invalid count")
    if n == 0:
        return None
    rate = events / n
    z2 = Z95**2
    center = (events + z2 / 2) / (n + z2)
    radius = Z95 * sqrt(n * rate * (1 - rate) + z2 / 4) / (n + z2)
    return [0.0 if events == 0 else center - radius, 1.0 if events == n else center + radius]


def operating_point(y: np.ndarray, p: np.ndarray, threshold: float) -> dict:
    y, p = _vectors(y, p)
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be within [0, 1]")
    flagged = p >= threshold
    tp = int(np.count_nonzero(flagged & (y == 1)))
    fp = int(np.count_nonzero(flagged & (y == 0)))
    positives = int(y.sum())
    negatives = len(y) - positives
    return dict(threshold=threshold, tp=tp, fp=fp, tn=negatives-fp, fn=positives-tp,
                positives=positives, negatives=negatives,
                precision=tp/(tp+fp) if tp+fp else None,
                tpr=tp/positives if positives else None, fpr=fp/negatives if negatives else None,
                tpr95=wilson(tp, positives), fpr95=wilson(fp, negatives))


def reliability(y: np.ndarray, p: np.ndarray) -> list[dict]:
    """Fixed probability bands [a,b), last closed at 1. Do not fabricate empty means."""
    y, p = _vectors(y, p)
    indices = np.searchsorted(np.arange(1, 10) / 10, p, side="right")
    result = []
    for i in range(10):
        member = indices == i
        n = int(member.sum())
        if n:
            events = int(y[member].sum())
            result.append(dict(lower=i/10, upper=(i+1)/10, n=n, events=events,
                               observed=events/n, predicted=float(p[member].mean()),
                               observed95=wilson(events, n)))
    return result


def _auc_samples(samples: np.ndarray, positives: int) -> np.ndarray:
    """Mann-Whitney rank form. The first columns are cases. Ties receive half credit."""
    negatives = samples.shape[1] - positives
    ranks = rankdata(samples, axis=1, method="average")
    return (ranks[:, :positives].sum(axis=1) - positives*(positives+1)/2)/(positives*negatives)


def _interval(values: np.ndarray) -> list[float]:
    return np.quantile(values, [0.025, 0.975]).tolist()


def holdout(y: np.ndarray, baseline: np.ndarray, raw: np.ndarray, calibrated: np.ndarray,
            *, draws: int = 1000, seed: int = 23) -> dict:
    """Stratify by the binary label and reuse sampled indices across all three predictions."""
    y = np.asarray(y)
    predictions = {name: _vectors(y, v)[1] for name, v in (
        ("baseline", baseline), ("raw", raw), ("calibrated", calibrated))}
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    if min(len(pos), len(neg), draws) < 1:
        raise ValueError("Need both labels and positive sample count")
    rng = np.random.default_rng(seed)
    rows = np.column_stack([rng.choice(group, size=(draws, len(group))) for group in (pos, neg)])
    report = {}
    losses = {}
    for name, scores in predictions.items():
        auc = _auc_samples(scores[rows], len(pos))
        losses[name] = ((scores - y)**2)[rows].mean(axis=1)
        report[name] = dict(auc=float(roc_auc_score(y, scores)),
                            brier=float(brier_score_loss(y, scores)),
                            auc95=_interval(auc), brier95=_interval(losses[name]))
    report["bootstrap"] = dict(seed=seed, draws=draws,
        brierDelta=report["calibrated"]["brier"]-report["raw"]["brier"],
        brierDelta95=_interval(losses["calibrated"]-losses["raw"]))
    report["thresholds"] = [operating_point(y, calibrated, i/100) for i in range(10, 91, 5)]
    report["reliability"] = reliability(y, calibrated)
    return report


def drift(reference: np.ndarray, observed: np.ndarray) -> float:
    """PSI using training-defined cuts, including separate ordinal levels for sparse bands."""
    reference, observed = np.asarray(reference, dtype=float), np.asarray(observed, dtype=float)
    for column in (reference, observed):
        if column.ndim != 1 or not column.size or not np.isfinite(column).all():
            raise ValueError("Expected nonempty finite columns")
    levels = np.unique(reference)
    if len(levels) <= 12:
        # Repeated quantiles used to merge e.g. credit counts 2, 3, 4 into one bucket.
        edges = (levels[:-1] + levels[1:]) / 2
        edges = np.r_[levels[0], edges, np.nextafter(levels[-1], np.inf)]
    else:
        edges = np.unique(np.quantile(reference, [.2, .4, .6, .8]))
        edges = edges[edges > levels[0]]
    bins = np.r_[-np.inf, edges, np.inf]

    def proportions(values: np.ndarray) -> np.ndarray:
        counts = np.histogram(values, bins)[0] + 0.5
        return counts / counts.sum()

    a, b = proportions(reference), proportions(observed)
    return float(np.sum((b-a)*np.log(b/a)))

