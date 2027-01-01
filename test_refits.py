import numpy as np
import pytest

from refits import SEEDS, evaluate
from simulation import partition, train


def test_stratified_partitions_are_disjoint_and_repeatable():
    y = np.repeat([0, 1], [700, 300])
    holdouts = set()
    for seed in SEEDS:
        groups = partition(y, seed)
        assert [len(g) for g in groups] == [600, 200, 200]
        assert [int(y[g].sum()) for g in groups] == [180, 60, 60]
        np.testing.assert_array_equal(np.sort(np.concatenate(groups)), np.arange(1000))
        for first, second in zip(groups, partition(y, seed), strict=True):
            np.testing.assert_array_equal(first, second)
        holdouts.add(frozenset(groups[2]))
    assert len(holdouts) == len(SEEDS)


def test_fresh_refits_match_reference_and_leave_cache_intact():
    reference = train()
    result = evaluate()
    assert train() is reference
    assert reference[4]["model"] == "german-23-v1"
    rows = result["runs"]
    assert [r["seed"] for r in rows] == list(SEEDS)
    assert len({r["raw_auc"] for r in rows}) > 1
    for name in ("baseline", "raw", "calibrated"):
        for metric in ("auc", "brier"):
            key = f"{name}_{metric}"
            assert rows[0][key] == pytest.approx(reference[4][name][metric])
            assert all(0 <= r[key] <= 1 for r in rows)
    deltas = sorted(r["calibrated_brier"] - r["raw_brier"] for r in rows)
    assert result["summary"]["brier_delta"] == {
        "min": deltas[0], "median": deltas[2], "max": deltas[-1]}
