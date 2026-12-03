# Independent evaluation

Made by `python -m tools.independent_evaluation`. The final system, frozen: gradient boosting, Critical if P(Critical) >= 0.05, plus the safety floor and the alert rule.

**Why two columns.** The 30 held-out patients were never used for training, but their results were looked at while choosing the model (until 3 December 2026), the alert rule (ADR 3), the safety floor and training on sensor dropouts (ADR 4). So they are a development test, not an independent one. The 120 new patients were simulated afterwards (seed 20261203, fixed before the first run, used for nothing else), and the frozen system was run on them once.

**Limit.** Both columns come from the same simulator. The new column is independent of every development decision, but not of the simulator's assumptions, so it says nothing about real patients or real sensors.

| Measure | held-out 30 (development) | new 120 (independent) |
|---|---|---|
| Patients | 30 | 120 |
| Readings | 17,696 | 71,069 |
| Critical readings | 1,173 | 2,826 |
| Recall: Critical, model alone | 0.972 | 0.952 |
| Recall: Critical, model + safety floor | 0.981 | 0.973 |
| Critical missed, model + safety floor | 22 | 76 |
| Precision: Critical, model + safety floor | 0.712 | 0.637 |
| False alarms per 100 Normal, model + safety floor | 0.80 | 0.34 |
| Accuracy, model + safety floor | 0.943 | 0.948 |
| F1 (macro), model + safety floor | 0.829 | 0.818 |
| Critical episodes found by an alert | 40 of 41 | 104 of 108 |
| False alerts | 5 | 49 |

![Confusion matrix, new patients](confusion_matrix_independent.png)

## Recall for Critical by patient group (model + safety floor)

| Group | held-out 30 (development): patients | new 120 (independent): patients | held-out 30 (development): recall | new 120 (independent): recall |
|---|---|---|---|---|
| Low risk | 7 | 37 | 0.959 | 0.993 |
| Medium risk | 14 | 65 | 0.996 | 0.968 |
| High risk | 9 | 18 | 0.962 | 0.969 |
| no diabetes | 20 | 71 | 0.994 | 0.991 |
| diabetes | 10 | 49 | 0.947 | 0.940 |
