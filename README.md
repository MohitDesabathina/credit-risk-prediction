# Risk Lab · Credit Risk Prediction

Compare logistic regression and gradient-boosted trees on historical Statlog German Credit data. Explore a fictional case to see how the model score, calibration and training range relate. Class 2 is a historical label with no defined default horizon.

[Implementation](simulation.py) · [Tests](test_model.py) · [Architecture](ARCHITECTURE.md) · [Model card](MODEL-CARD.md) · [Benchmark](BENCHMARK.md) · [CI runs](https://github.com/MohitDesabathina/credit-risk-prediction/actions/workflows/ci.yml)

[Regression test](https://github.com/MohitDesabathina/credit-risk-prediction/blob/bca06bd7536358c42ddd4bffdcbe5faec0fc9dcc/test_model.py#L22) · The base value plus feature contributions must recover the raw margin. Age is excluded from the explanation.

> **Project history.** Published on GitHub in December 2026. The commit history includes reconstructed milestones. [Development notes](STATUS.md) explain the dates and the scope of the tests.

## Local setup

Windows x64 with Python 3.14.11. Set PYTHON to the pinned interpreter, run setup.bat, verify.bat fast, verify.bat full and run.bat. Open the printed loopback URL and stop with Ctrl+C. Mac scripts use sh setup.sh, sh verify.sh fast, sh verify.sh full and sh run.sh. macOS not runtime-verified. The lock only covers the resolved Windows wheels. Platform-specific dependencies may need additional Mac hashes.
Use setup.bat offline after restoring verified .runtime/vendor and .runtime/wheels plus .runtime/credit.zip. On checksum failure preserve the damaged cache for inspection and restore a separate known good copy. Reproduce release.ps1 with Git, PowerShell 7, Edge and PYTHON configured. The simulator is intended for one trusted workstation without authentication. Back up .runtime after shutdown. Preserve damaged databases and restore a known good copy separately.

## Score a fictional case

Use only synthetic inputs for interactive trials. No credit decisions or personal details. Use Score trial for a new simulation. Open /report for held-out metrics and /runs for recent trials. POST /runs with X-Lab set to local and a body like {"key":"0123456789abcdef0123456789abcdef","months":18,"amount":3000,"band":2,"credits":1}. The amount is in historical DM units. GET /runs/{key} returns a saved result. Reuse a key only for identical input. Invalid cases return 422. Conflicting IDs return 409.

Training runs locally on startup after the dataset checksum is verified. No executable model is downloaded. See MODEL-CARD.md before interpreting anything.

## Trial search and sensitivity analysis
Save a fictional trial, inspect the training support and search the last 40 by label or ID. The sensitivity control changes only aggregate holdout metrics. Export JSON contains the selected saved scenario. See MODEL-CARD.md for limitations.
