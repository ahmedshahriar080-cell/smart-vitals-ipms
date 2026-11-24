# ADR 1: My first model, and the baseline it must beat

**Status:** accepted (superseded in part by ADR 2, which picks the final model)
**Date:** 11 November 2026

## Context
The model must classify each reading as Normal, Warning or Critical (R3). A missed Critical means no alert (R4); a false Critical is a false alarm (R9). A missed Critical is worse for the patient; too many false alarms tire clinicians, so I report both.

## Options considered
- A baseline with no learning (always the most common label: Normal)
- A random forest (200 trees, gaps filled with the median)
- Other learners (logistic regression, gradient boosting): compared in notebook 02

## Decision
Use the **random forest** as the first model for the end-to-end version: it copes with gaps, needs no scaling and beats the baseline clearly. The final choice between models is made in notebook 02, on the same unseen patients, with the Critical threshold tuned.

## Evidence
Data: `data/sim_vitals.csv`, 88,693 usable rows from 150 simulated patients. Test set: 17,696 rows from 30 patients the model never saw.

| Measure | Baseline | First model (random forest) |
|---|---|---|
| accuracy | 0.858 | 0.955 |
| balanced accuracy | 0.333 | 0.877 |
| F1 (macro) | 0.308 | 0.864 |
| recall: Critical | 0.0 | 0.807 |

Confusion matrix (rows: truth, columns: what the model said):

| Truth \ Model said | Normal | Warning | Critical |
|---|---|---|---|
| Normal | 14,801 | 342 | 34 |
| Warning | 131 | 1,143 | 72 |
| Critical | 51 | 175 | 947 |

The model missed 226 of 1,173 Critical readings and raised 34 false Critical alarms among 15,177 Normal readings. Its recall for Critical (0.807) is below my target of 0.90.

## Consequences
- **Better:** a clear step above the baseline on every measure, tested on unseen patients, and a saved model the API can load.
- **Worse:** the target recall is not reached with the default decision, so I must tune the Critical threshold and measure the false alarms that costs. A forest is harder to explain than a straight line, so each alert shows which vitals are outside their range. The labels come from my own rule, so the model largely re-learns that rule: a limitation I state in the report.
