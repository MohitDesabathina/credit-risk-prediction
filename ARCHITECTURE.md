# Model lab
Train and evaluate locally on independent splits using a fixed seed. Use a small numeric feature set. Keep the age attribute out of model inputs. Calibrate margins on a separate subset and use XGBoost native TreeSHAP to explain the margin. Preserve synthetic trials in SQLite. Ship source and aggregate results only.
