# german-23-v1

## Sensitivity to the data split

After setup, run `.venv\Scripts\python.exe refits.py` on Windows. The [experiment](refits.py) prints aggregate JSON for five stratified splits using seeds 23, 41, 59, 71 and 89. Each split starts with fresh estimators. It fits the scaler, logistic baseline and boosted trees on 600 records, calibrates on a separate 200 and evaluates all variants on the same remaining 200. The tree seed stays at 23 to isolate split sensitivity. The interactive model continues to use split 23.

Compare the minimum, median and maximum AUC and Brier loss across splits. Negative paired Brier differences favor calibration. Repeated splits reuse observations, so their range is descriptive. It cannot provide independent replication, a confidence interval or external validation. The [tests](test_refits.py) check partition membership, stratification, reproducibility and agreement with the interactive model at seed 23.

## Reference split
Purpose is education on model diagnostics. The historical class 2 is treated as adverse. This is a proxy without an established time horizon for default. Never use scores for credit decisions, eligibility or real people.

Use 1,000 Statlog records with a seeded stratified split (23). Fit on 600 rows. Train a sigmoid on margins for 200 separate calibration records. Compute metrics once on the 200-row holdout. Four numeric inputs are duration, amount, installment band and existing credits. The baseline uses standardized logistic regression. XGBoost uses 60 trees, depth 3 and learning rate 0.06. XGBoost native TreeSHAP contributions add to the raw margin after including the base value. They do not explain causal effects or probability-point changes.
Held-out AUC was 0.5675 for the baseline and 0.6576 for both tree variants. Brier loss changed from 0.20003 to 0.19956 after calibration. This small difference in one split does not establish an improvement.
Age is used only for evaluation. At threshold 0.30 the 84 cases under 30 had 32.7% false positive and 59.4% true positive rates. The other 116 had 31.8% and 46.4%. For younger cases the mean estimate was 29.9% versus 38.1% observed. Group uncertainty, proxy variables and historical selection bias remain. No fairness or modern population validity conclusion is warranted.
The drift view compares 20–40 recent synthetic trials against training data using midpoint cuts for features with up to 12 distinct training values and quantile cuts otherwise. Both distributions use 0.5 additive smoothing. PSI over 0.2 is a review heuristic only. No population monitoring or model updates occur.

## Uncertainty and support · 2026-12-30
Use 1,000 paired stratified resamples of the fixed 200-record holdout with seed 23. Preserve the observed class counts, resample the same indices across models and take the 2.5th and 97.5th percentiles. AUC uses average ranks for ties. Calibrated AUC 0.658 (0.580–0.734), Brier 0.19956 (0.18976–0.20930). Paired calibrated minus raw Brier −0.00047 (−0.00499 to 0.00403) spans zero. These intervals condition on a fixed training run and class mixture. They exclude refitting and population changes.

Populated fixed probability deciles show average estimates versus historical labels. Wilson intervals are pointwise. Thresholds are descriptive only. Sparse categories have weak support. For features with up to 12 distinct training values, drift now uses midpoints and outside tails to avoid merging ordinal categories. Numerical features with more values use training quantiles. Half-count smoothing remains. Min/max flags cannot detect unsupported combinations. Old records are unchanged and may omit training bounds.
