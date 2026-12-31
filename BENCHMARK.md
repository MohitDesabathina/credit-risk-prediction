# Scoring and persistence

The [CI workflow](.github/workflows/ci.yml) measures the following operation on a shared GitHub runner.

**Score and save one synthetic trial** · 500 samples from `evidence/hot.csv`.

Open a successful [workflow run](https://github.com/MohitDesabathina/credit-risk-prediction/actions/workflows/ci.yml) to see p50, p95 and p99 in milliseconds. The summary sorts nanoseconds and takes one-based rank `ceil(n × p / 100)`. The measurement step also prints the numeric samples in its log. Timing varies with runner load. The check validates the sample count and format, without a latency threshold.

## Historical workstation results

The original raw files are unavailable in this checkout. The figures below describe a separate run and cannot be verified from the new CI timings.

Windows x64 Core i5-12500T, Python 3.14.11, XGBoost 3.5.0, scikit-learn 1.10.0. Train once, populate 1,000 synthetic trials and time the next 500 individually. Includes both model scores, native TreeSHAP, digest, SQLite commit and readback. Excludes startup and HTTP. The reported nearest ranks 250, 475 and 495 from the original `evidence/hot.csv` (nanoseconds) gave p50 17.4787 ms, p95 28.2444 ms and p99 38.1817 ms. Single local writer and one run. The script also generates `evidence/metrics.json` from the training report. Model evaluation uses historical data, while the timed inputs are synthetic.

## Generate a new sample

After `setup.bat`, use Command Prompt in the project root. The script needs an existing output directory and replaces files with the same names. Save any earlier results separately.

```bat
if not exist evidence mkdir evidence
.venv\Scripts\python.exe bench.py
```

The checkout contains the harness and the historical summary above. The original raw files are not committed. Sort the new `elapsed_ns` column and divide the selected values by 1,000,000 to compare milliseconds. The timer includes an in-transaction readback and the commit, with no separate read from a second connection.
