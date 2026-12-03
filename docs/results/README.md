# Results

Every score is measured on patients the model was not trained on. **The independent result of the final system is in `independent_evaluation.md`**: 120 new patients, simulated after every decision was frozen and run once. `scorecard.md` and the notebook results use the 30 held-out patients, which were also used to make decisions, so they are development results. The notebook results record how each decision was made, with the model as it was then.

| File | What it shows |
|---|---|
| `first_model.md` | The first model against the baseline (notebook 01, ADR 1) |
| `model_comparison.md`, `metrics.json`, `tradeoff.png`, `confusion_matrix_comparison.png` | Logistic regression, random forest and gradient boosting compared, the threshold for Critical, results by patient group and on 60 other patients (notebook 02, ADR 2) |
| `independent_evaluation.md`, `independent_evaluation.json`, `confusion_matrix_independent.png` | **The independent result** of the final system (model, threshold, safety floor, alert rule) on 120 new patients, run once. Made by `python -m tools.independent_evaluation` |
| `scorecard.md`, `dropout_before_after.png`, `confusion_matrix.png` | The final model on the 30 development patients (ADR 4): headline scores, confusion matrix, results by patient group, on 60 other patients, and when one sensor stops working, before and after training on sensor dropouts. Made by `python -m tools.scorecard` |
| `carbon.md`, `carbon.png` | Carbon estimate per patient-day (SCI). Made by `python -m tools.carbon` |
| `try_the_doors.md` | The security door check: 40 attempts, as the wrong and the right person, against the API and the dashboard. Made by `python -m tools.try_the_doors` |
| `alert_policy_and_outage.md`, `alert_policies.png` | Four alert rules compared, and what happens during a 30-minute network outage (notebook 03, ADR 3) |
