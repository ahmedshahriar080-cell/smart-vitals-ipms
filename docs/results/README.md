# Results

Written by the notebooks in `notebooks/`. Every score is measured on patients the model never saw.

| File | What it shows |
|---|---|
| `first_model.md` | The first model against the baseline (notebook 01, ADR 1) |
| `model_comparison.md`, `metrics.json`, `tradeoff.png` | Logistic regression, random forest and gradient boosting compared, the threshold for Critical, results by patient group and on 60 brand-new patients (notebook 02, ADR 2) |
| `confusion_matrix.png` | The confusion matrix of the chosen model |
| `alert_policy_and_outage.md`, `alert_policies.png` | Four alert rules compared, and what happens during a 30-minute network outage (notebook 03, ADR 3) |
