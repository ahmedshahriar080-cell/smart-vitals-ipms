# Model comparison

> Measured with the model as it was before ADR 4 (trained without long sensor dropouts). The final model's results are in [`scorecard.md`](scorecard.md); the independent result of the final system is in [`independent_evaluation.md`](independent_evaluation.md).

Data: `data/sim_vitals.csv`. Held-out set: 17,696 readings from 30 patients no model was trained on. Their results were looked at during development, so they are development results, not an independent test.

## Validation: the 120 learning patients only (used for the choice)

Out-of-fold predictions (4 folds), each model at its own threshold. Models within 0.1 false alarms per 100 Normal readings of the fewest count as a tie, and the tie goes to the smaller file (`choose_model` in `src/svitals/training.py`, ADR 2).

|                     |   recall: Critical |   precision: Critical |   F1 (macro) |   false alarms per 100 Normal |   threshold |   model KB |
|:--------------------|-------------------:|----------------------:|-------------:|------------------------------:|------------:|-----------:|
| logistic regression |              0.931 |                 0.18  |        0.429 |                        13.156 |        0.13 |          3 |
| random forest       |              0.932 |                 0.671 |        0.817 |                         0.449 |        0.21 |       5486 |
| gradient boosting   |              0.925 |                 0.657 |        0.825 |                         0.476 |        0.05 |        444 |

## Default decision

|                          |   accuracy |   balanced accuracy |   F1 (macro) |   precision: Critical |   recall: Critical |   false alarms per 100 Normal |   Critical missed |
|:-------------------------|-----------:|--------------------:|-------------:|----------------------:|-------------------:|------------------------------:|------------------:|
| baseline (always Normal) |      0.858 |               0.333 |        0.308 |                 0     |              0     |                         0     |              1173 |
| logistic regression      |      0.79  |               0.698 |        0.607 |                 0.542 |              0.685 |                         1.627 |               370 |
| random forest            |      0.947 |               0.896 |        0.857 |                 0.867 |              0.868 |                         0.389 |               155 |
| gradient boosting        |      0.959 |               0.914 |        0.88  |                 0.876 |              0.877 |                         0.356 |               144 |

## Held-out patients (development), threshold tuned on the learning patients

|                     |   accuracy |   balanced accuracy |   F1 (macro) |   precision: Critical |   recall: Critical |   false alarms per 100 Normal |   Critical missed |   threshold |
|:--------------------|-----------:|--------------------:|-------------:|----------------------:|-------------------:|------------------------------:|------------------:|------------:|
| logistic regression |      0.722 |               0.581 |        0.417 |                 0.202 |              0.939 |                        20.702 |                71 |        0.13 |
| random forest       |      0.939 |               0.877 |        0.822 |                 0.716 |              0.982 |                         0.87  |                21 |        0.21 |
| gradient boosting   |      0.948 |               0.884 |        0.838 |                 0.718 |              0.969 |                         0.745 |                36 |        0.05 |

**Chosen: gradient boosting, threshold 0.05.**

## Rule on measured values against the model

|                            |   accuracy |   balanced accuracy |   F1 (macro) |   precision: Critical |   recall: Critical |   false alarms per 100 Normal |   Critical missed |
|:---------------------------|-----------:|--------------------:|-------------:|----------------------:|-------------------:|------------------------------:|------------------:|
| rule on measured values    |      0.961 |               0.858 |        0.87  |                 0.896 |              0.802 |                         0.158 |               232 |
| gradient boosting, default |      0.959 |               0.914 |        0.88  |                 0.876 |              0.877 |                         0.356 |               144 |
| gradient boosting, tuned   |      0.948 |               0.884 |        0.838 |                 0.718 |              0.969 |                         0.745 |                36 |

## By patient group (chosen model, tuned)

|             |   patients |   Critical readings |   recall: Critical |   false alarms per 100 Normal |
|:------------|-----------:|--------------------:|-------------------:|------------------------------:|
| Low risk    |          7 |                  74 |              1     |                          0.42 |
| Medium risk |         14 |                 681 |              0.993 |                          0.83 |
| High risk   |          9 |                 418 |              0.926 |                          0.91 |
| no diabetes |         20 |                 855 |              0.998 |                          0.78 |
| diabetes    |         10 |                 318 |              0.893 |                          0.66 |

## 60 other patients (seed 2024; their result was seen during development)

|                             |   value |
|:----------------------------|--------:|
| accuracy                    |   0.958 |
| balanced accuracy           |   0.879 |
| F1 (macro)                  |   0.827 |
| precision: Critical         |   0.645 |
| recall: Critical            |   0.947 |
| false alarms per 100 Normal |   0.293 |
| Critical missed             |  64     |

## Cost

|                          |   file size (KB) |   time per 1,000 readings (ms) |
|:-------------------------|-----------------:|-------------------------------:|
| baseline (always Normal) |                1 |                            0.1 |
| logistic regression      |                3 |                            1.1 |
| random forest            |             5486 |                           11   |
| gradient boosting        |              444 |                            9.1 |

![Trade-off](tradeoff.png)

![Confusion matrices](confusion_matrix_comparison.png)
