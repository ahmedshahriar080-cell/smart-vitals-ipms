# Model scorecard

The final model (gradient boosting, Critical if P >= 0.05, trained with sensor dropouts: ADR 4) on 17,696 readings from 30 held-out patients (1,173 truly Critical). Made by `python -m tools.scorecard`.

**These are development results.** No model was trained on these patients, but their results were looked at while choosing the model (until 3 December 2026), the alert rule (ADR 3), the safety floor and dropout training (ADR 4), so they are not an independent test. **The independent result is in [`independent_evaluation.md`](independent_evaluation.md)**: 120 new patients, run once on the frozen system.

## Headline

|                             |   final model |
|:----------------------------|--------------:|
| accuracy                    |         0.944 |
| balanced accuracy           |         0.884 |
| F1 (macro)                  |         0.83  |
| precision: Critical         |         0.713 |
| recall: Critical            |         0.972 |
| false alarms per 100 Normal |         0.791 |
| Critical missed             |        33     |

On **60 other patients** (simulated with a different seed and used for no choice in the code, but their result was seen during development): recall for Critical 0.95, 0.36 false alarms per 100 Normal readings.

![Confusion matrix](confusion_matrix.png)

## By patient group

Small groups give shaky numbers, so the last column says how much one reading moves the recall.

|             |   patients |   Critical readings |   recall: Critical |   false alarms per 100 Normal |   Critical missed | one reading moves recall by   |
|:------------|-----------:|--------------------:|-------------------:|------------------------------:|------------------:|:------------------------------|
| Low risk    |          7 |                  74 |              0.959 |                          0.73 |                 3 | 1.4 points                    |
| Medium risk |         14 |                 681 |              0.991 |                          0.76 |                 6 | 0.1 points                    |
| High risk   |          9 |                 418 |              0.943 |                          0.91 |                24 | 0.2 points                    |
| no diabetes |         20 |                 855 |              0.994 |                          0.88 |                 5 | 0.1 points                    |
| diabetes    |         10 |                 318 |              0.912 |                          0.6  |                28 | 0.3 points                    |

## When one sensor stops working

The vital is missing from every test reading, as if that sensor sent nothing for the whole 10 hours. The labels still come from the true values: the patient is just as ill. "Before" is the same model type trained without sensor dropouts (ADR 2); "final" also learned from them (ADR 4).

**Recall for Critical** (higher is better):

|                          |   final (ADR 4) |   before (ADR 2) |   random forest |   logistic regression |   points rule, no model |
|:-------------------------|----------------:|-----------------:|----------------:|----------------------:|------------------------:|
| no dropout               |           0.972 |            0.969 |           0.982 |                 0.939 |                   0.802 |
| SpO2 drops out           |           0.967 |            0.828 |           0.869 |                 0.361 |                   0.56  |
| heart rate drops out     |           0.918 |            0.988 |           0.78  |                 0.911 |                   0.509 |
| blood pressure drops out |           0.905 |            1     |           0.898 |                 1     |                   0.275 |
| temperature drops out    |           0.965 |            0.941 |           0.973 |                 0.039 |                   0.698 |

**False alarms per 100 Normal readings** (lower is better). A model can catch more Critical readings by calling far more readings Critical, so read both tables together:

|                          |   final (ADR 4) |   before (ADR 2) |   random forest |   logistic regression |   points rule, no model |
|:-------------------------|----------------:|-----------------:|----------------:|----------------------:|------------------------:|
| no dropout               |            0.79 |             0.74 |            0.87 |                 20.7  |                    0.16 |
| SpO2 drops out           |            3.25 |             0.76 |            0.93 |                  0.01 |                    0.15 |
| heart rate drops out     |            1.73 |             7.24 |            0.61 |                 37.25 |                    0.15 |
| blood pressure drops out |            3.04 |            74.13 |           12.7  |                100    |                    0    |
| temperature drops out    |            0.73 |             0.59 |            0.7  |                  0    |                    0.16 |

**Alerts a clinician would get** with the API's alert rule (2 Critical in a row, or one at least 90% sure; one alert per episode), in 300 patient-hours:

|                          | final (ADR 4): episodes found   |   final (ADR 4): false alerts | before (ADR 2): episodes found   |   before (ADR 2): false alerts |
|:-------------------------|:--------------------------------|------------------------------:|:---------------------------------|-------------------------------:|
| no dropout               | 40 of 41                        |                             5 | 40 of 41                         |                              4 |
| SpO2 drops out           | 41 of 41                        |                            24 | 39 of 41                         |                              5 |
| heart rate drops out     | 38 of 41                        |                            19 | 40 of 41                         |                             55 |
| blood pressure drops out | 41 of 41                        |                            17 | 41 of 41                         |                             61 |
| temperature drops out    | 40 of 41                        |                            10 | 40 of 41                         |                              6 |

![Before and after training on sensor dropouts](dropout_before_after.png)
