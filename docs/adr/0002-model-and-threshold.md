# ADR 2: Gradient boosting, with a low threshold for Critical

**Status:** accepted
**Date:** 11 November 2026

## Context
ADR 1's first model caught too few Critical readings for my target (recall for Critical of at least 0.90 on patients the model has never seen). A missed Critical reading is a missed alert (R4). But every extra false alarm interrupts a clinician, and too many cause alarm fatigue. I need a model, and a rule for how sure it must be before it says Critical.

## Options considered
All trained on the same 120 patients and scored on the same 30 unseen patients (17,696 readings, 1,173 Critical). Source: `notebooks/02_model_comparison.ipynb`.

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
Use **gradient boosting** and call a reading Critical when its probability of being Critical reaches **0.05**. Among the models that reach the target it has the fewest false alarms. The threshold is stored in `models/model.json`, next to the model the API loads.

## Evidence
- Recall for Critical rises from 0.877 to **0.969**: missed Critical readings fall from 144 to 36 of 1,173.
- The cost: Normal readings called Critical rise from 54 to 113 of 15,177 (0.74 per 100), and precision for Critical falls from 0.876 to 0.718.
- Logistic regression reaches the target only with 20.7 false alarms per 100 Normal readings: unusable.
- The rule alone, on measured values, catches 0.802: the model's use of the last five readings smooths sensor noise.
- On 60 brand-new patients (never used for any choice): recall 0.947, 0.29 false alarms per 100 Normal.
- Size and speed: 444 KB (random forest: 5,486 KB), about 11 ms per 1,000 readings on a CPU.

## Consequences
- **Better:** the target is met on unseen patients and on a new cohort; the model is small and fast enough to run anywhere.
- **Worse:** about 28 in every 100 Critical calls are not truly Critical (most are Warning readings). I manage this with the alert policy in ADR 3: an alert needs confirmation, and there is one alert per episode.
- **Worse:** recall is lower for patients with diabetes (0.893 on 10 test patients) than without (0.998). The group is small, but I report it and would look at glucose episodes first with more data.
- **Limits:** the labels come from my own rule, so this shows the system finds what the rule calls Critical, not that the rule is clinically right. I chose the model by looking at the test patients, which is why I checked a new cohort. Gradient boosting is hard to explain, so each alert shows which vitals are outside their range.
