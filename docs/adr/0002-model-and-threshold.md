# ADR 2: Gradient boosting, with a low threshold for Critical

**Status:** accepted (corrected on 3 December 2026: see *Correction* below)
**Date:** 11 November 2026

## Context
ADR 1's first model caught too few Critical readings for my target (recall for Critical of at least 0.90 on patients the model has never seen). A missed Critical reading is a missed alert (R4). But every extra false alarm interrupts a clinician, and too many cause alarm fatigue. I need a model, and a rule for how sure it must be before it says Critical.

## Options considered
All trained on the same 120 learning patients and scored on the same 30 held-out patients (17,696 readings, 1,173 Critical). Source: `notebooks/02_model_comparison.ipynb`. No model was trained on the 30, but until 3 December their results were used to choose the model, so the tables below are **development results**, not an independent test.

**Default decision (the most likely label):**

| Model | Accuracy | F1 (macro) | Precision: Critical | Recall: Critical | False alarms per 100 Normal | Critical missed (of 1,173) |
|---|---|---|---|---|---|---|
| baseline (always Normal) | 0.858 | 0.308 | 0.000 | 0.000 | 0.00 | 1,173 |
| logistic regression | 0.790 | 0.607 | 0.542 | 0.685 | 1.63 | 370 |
| random forest | 0.947 | 0.857 | 0.867 | 0.868 | 0.39 | 155 |
| gradient boosting | 0.959 | 0.880 | 0.876 | 0.877 | 0.36 | 144 |

**Critical threshold tuned on the learning patients only:**

| Model | Accuracy | F1 (macro) | Precision: Critical | Recall: Critical | False alarms per 100 Normal | Critical missed (of 1,173) |
|---|---|---|---|---|---|---|
| logistic regression | 0.722 | 0.417 | 0.202 | 0.939 | 20.70 | 71 (threshold 0.13) |
| random forest | 0.939 | 0.822 | 0.716 | 0.982 | 0.87 | 21 (threshold 0.21) |
| gradient boosting | 0.948 | 0.838 | 0.718 | 0.969 | 0.74 | 36 (threshold 0.05) |

Also considered: the points rule applied directly to the measured values, with no model: recall 0.802, 0.16 false alarms per 100 Normal.

## Decision
Use **gradient boosting** and call a reading Critical when its probability of being Critical reaches **0.05**. The threshold is chosen on the learning patients only and stored in `models/model.json`, next to the model the API loads. How the model is chosen was corrected on 3 December 2026 (below): the choice now uses only the learning patients, and gradient boosting stays.

## Evidence
- Recall for Critical rises from 0.877 to **0.969**: missed Critical readings fall from 144 to 36 of 1,173.
- The cost: Normal readings called Critical rise from 54 to 113 of 15,177 (0.74 per 100), and precision for Critical falls from 0.876 to 0.718.
- Logistic regression reaches the target only with 20.7 false alarms per 100 Normal readings: unusable.
- The rule alone, on measured values, catches 0.802: the model's use of the last five readings smooths sensor noise.
- On 60 other patients (seed 2024; used for no choice in the code, but their result was seen during development): recall 0.947, 0.29 false alarms per 100 Normal.
- Size and speed: 444 KB in the comparison (random forest: 5,486 KB); the deployed file, also trained on the sensor-dropout copies (ADR 4), is 474,063 bytes (463 KB), about 9 to 11 ms per 1,000 readings on a CPU (it varies a little between runs).

## Correction (3 December 2026)
**What was wrong.** A review found that `svitals.training.main()` and notebook 02 chose the model by its results on the 30 held-out patients. The thresholds were already chosen on the learning patients, but the model choice was not, so the 30 patients' results could not count as an independent test.

**What changed.** The choice now reads only **validation** scores: out-of-fold predictions of the 120 learning patients (4 folds; each patient is predicted by a model that never saw them). The 30 held-out patients are scored only after the choice (`choose_model` in `src/svitals/training.py`; checked by `test_the_model_is_chosen_on_validation_never_on_the_test_patients`).

| Model (validation, learning patients only) | Recall: Critical | False alarms per 100 Normal | Threshold | Model file |
|---|---|---|---|---|
| logistic regression | 0.931 | 13.16 | 0.13 | 3 KB |
| random forest | 0.932 | **0.45** | 0.21 | 5,486 KB |
| gradient boosting | 0.925 | 0.48 | 0.05 | **444 KB** |

Model file sizes are for each model trained on the learning patients for this comparison (joblib, compression level 3). The deployed gradient-boosting file is a little larger (463 KB) because it is also trained on the sensor-dropout copies (ADR 4).

All three reach the recall target. Under the old rule (fewest false alarms), random forest would win by 0.03 false alarms per 100 Normal readings. **Tie rule:** models within 0.1 false alarms per 100 Normal readings of the fewest count as a tie, and a tie goes to the smallest model file. Gradient boosting is about 12 times smaller (444 KB against 5,486 KB), which means less storage, a faster start and less energy (`docs/results/carbon.md`), and it fits the lightweight deployment this project aims for. **This tie rule was set on 3 December 2026, after seeing these validation numbers (never the held-out ones), and is recorded here for that reason.** Retrained with the corrected code, the final model file is byte for byte the same as before.

**Independent evaluation.** Because the 30 held-out patients had already been looked at, they cannot become independent again. The other decisions judged on them (the alert rule in ADR 3, the safety floor, ADR 4) are covered by the same limit. So the frozen system was run once on **120 new simulated patients** (seed 20261203, fixed before the run, used for nothing else): recall for Critical 0.952 for the model alone and 0.973 with the safety floor, 0.34 false alarms per 100 Normal readings, precision for Critical 0.637, 104 of 108 Critical episodes alerted with 49 false alerts in 1,200 patient-hours (`docs/results/independent_evaluation.md`). These replace 0.972 as the independent result. They come from the same simulator, so a check on real, labelled patient data is still needed.

## Consequences
- **Better:** the target is met on validation and on 120 new patients that no decision saw; the model is small and fast enough to run anywhere.
- **Worse:** about 28 in every 100 Critical calls are not truly Critical (most are Warning readings). I manage this with the alert policy in ADR 3: an alert needs confirmation, and there is one alert per episode.
- **Worse:** recall is lower for patients with diabetes (0.893 on 10 test patients) than without (0.998). The group is small, but I report it and would look at glucose episodes first with more data.
- **Limits:** the labels come from my own rule, so this shows the system finds what the rule calls Critical, not that the rule is clinically right. I first chose the model by looking at the held-out patients; that is corrected above, and the independent result comes from 120 new patients. Gradient boosting is hard to explain, so each alert shows which vitals are outside their range.
