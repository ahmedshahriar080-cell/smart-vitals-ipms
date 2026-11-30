# Results

Every score is measured on patients the model never saw. **The final model's results are in `scorecard.md`.** The notebook results record how each decision was made, with the model as it was then.

| File | What it shows |
|---|---|
| `first_model.md` | The first model against the baseline (notebook 01, ADR 1) |
| `model_comparison.md`, `metrics.json`, `tradeoff.png` | Logistic regression, random forest and gradient boosting compared, the threshold for Critical, results by patient group and on 60 brand-new patients (notebook 02, ADR 2) |
| `scorecard.md`, `dropout_before_after.png`, `confusion_matrix.png` | **The final model** (ADR 4): headline scores, confusion matrix, results by patient group, on 60 brand-new patients, and when one sensor stops working, before and after training on sensor dropouts. Made by `python -m tools.scorecard` |
| `carbon.md`, `carbon.png` | Carbon estimate per patient-day (SCI). Made by `python -m tools.carbon` |
| `try_the_doors.md` | The security door check: 32 attempts, as the wrong and the right person, against the API and the dashboard. Made by `python -m tools.try_the_doors` |
| `alert_policy_and_outage.md`, `alert_policies.png` | Four alert rules compared, and what happens during a 30-minute network outage (notebook 03, ADR 3) |
