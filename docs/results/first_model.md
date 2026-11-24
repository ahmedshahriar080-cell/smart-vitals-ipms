# First model results (13 Nov 2026)

- Data: `sim_vitals.csv` (88693 rows, 14 feature columns)
- Predicting: `status`
- Test set: 17696 rows, from 30 patients the model never saw

| Measure | Baseline | First model |
|---|---|---|
| accuracy | 0.858 | 0.955 |
| balanced accuracy | 0.333 | 0.877 |
| precision (macro) | 0.286 | 0.859 |
| recall (macro) | 0.333 | 0.877 |
| F1 (macro) | 0.308 | 0.864 |
| recall: Critical | 0.0 | 0.807 |

My target: recall for Critical of at least 0.90 on patients the model has never seen
