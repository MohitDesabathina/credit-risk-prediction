"""Descriptive split sensitivity for the local historical dataset."""
import json
from statistics import median

from simulation import fit_split


SEEDS = (23, 41, 59, 71, 89)


def evaluate():
    rows = []
    for seed in SEEDS:
        report = fit_split(seed)[4]
        row = {"seed": seed}
        for name in ("baseline", "raw", "calibrated"):
            for metric in ("auc", "brier"):
                row[f"{name}_{metric}"] = report[name][metric]
        row["brier_delta"] = row["calibrated_brier"] - row["raw_brier"]
        rows.append(row)
    summary = {}
    for metric in rows[0]:
        if metric == "seed":
            continue
        values = [r[metric] for r in rows]
        summary[metric] = {"min": min(values), "median": median(values), "max": max(values)}
    return {"runs": rows, "summary": summary}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2, allow_nan=False))
