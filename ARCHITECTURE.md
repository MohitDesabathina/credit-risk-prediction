# Model lab
Train and evaluate locally on independent splits using a fixed seed. Use a small numeric feature set. Keep the age attribute out of model inputs. Calibrate margins on a separate subset and use XGBoost native TreeSHAP to explain the margin. Preserve synthetic trials in SQLite. Ship source and aggregate results only.

## From historical records to a trial

```mermaid
flowchart TD
    A[1000 historical rows] -->|Stratified split| B[600 fit rows]
    A --> C[200 calibration rows]
    A --> D[200 holdout rows]
    B --> E[Standardized logistic baseline]
    B --> F[XGBoost]
    F -->|Margins on calibration rows| G[Sigmoid calibration]
    C -->|Labels| G
    E --> H[Compare held-out predictions]
    F --> H
    G --> H
    D --> H
```

[Training](simulation.py) selects duration, amount in historical DM, installment band and existing credit count. The baseline learns its scaling on the fit rows only. The tree model uses a fixed configuration and can represent nonlinear relationships. A second logistic model learns the mapping from tree margin to probability on the calibration rows. Neither fitting step uses holdout labels.

Use AUC for ranking and Brier loss for probability error. Choosing a threshold after inspecting holdout outcomes would require a fresh evaluation sample for an independent performance estimate. The [model card](MODEL-CARD.md) reports uncertainty and subgroup results for this split.

Each trial checks that the TreeSHAP contributions plus the base value reproduce the raw margin. A positive contribution raises that margin. Its magnitude cannot be read as a percentage-point change in probability. Synthetic trials are stored separately and do not update the fitted models.
