# Model card: Smart Vitals deterioration model

A short, honest description of what the model is for, how well it works, for whom, and where it fails, following the idea of model cards (Mitchell et al., 2019). Numbers come from [`results/scorecard.md`](results/scorecard.md); the reasons for each choice are in the decision records [`adr/`](adr/).

| | |
|---|---|
| **What it is** | A gradient boosting classifier (scikit-learn `HistGradientBoostingClassifier`) that labels each reading **Normal, Warning or Critical**. It says Critical when its probability of Critical reaches **0.05** (ADR 2). In the live system its answer is never lower than the points rule on the measured reading (a safety floor: recall for Critical 0.973 instead of 0.952 on 120 new patients) |
| **Inputs** | Heart rate, SpO2, blood pressure, temperature and glucose (glucose only for patients with diabetes); the patient's risk group and diabetes; and a short memory of the last 5 readings (14 inputs). Missing values are allowed |
| **Trained on** | 120 simulated patients, plus copies of some of them with one sensor dead for the whole time (ADR 4). Chosen on those patients only (validation), with a tie rule in favour of the smaller file (ADR 2, corrected 3 December 2026). Retrained 3 December 2026: the file is byte for byte the same as the 30 November one |
| **Version** | `models/model.joblib` (474,063 bytes, 463 KB) with `models/model.json`. Rebuilt with `python -m tools.train`; the same data and library versions give the same file, byte for byte |

## Intended use
- **Use:** flag possible deterioration in adults monitored at home, so that a **clinician reviews the patient**. It is decision support: the clinician decides. It is a teaching prototype, **not a medical device**.
- **Not for:** diagnosis or treatment decisions; real patients (it has never seen real data); children or pregnant women (the labels follow NEWS2-inspired adult ranges); patients without a working wearable and phone.

## How well it works
**Independent result:** 120 new simulated patients (71,069 readings, 2,826 truly Critical), made after every decision was frozen and run once (`docs/results/independent_evaluation.md`). "System" means the model plus the safety floor, as in the live API.

| Measure | Model alone | System |
|---|---|---|
| Recall for Critical (Critical readings caught) | 0.952 | **0.973** (target: at least 0.90) |
| Critical readings missed | 137 of 2,826 | 76 of 2,826 (74 called Warning, 2 called Normal) |
| Precision for Critical | 0.638 | 0.637 |
| False alarms | 0.34 per 100 Normal readings | 0.34 per 100 Normal readings |
| Accuracy | 0.948 | 0.948 |
| F1 (macro) | 0.816 | 0.818 |

With the alert rule (2 Critical readings in a row, or one at least 90% sure), 104 of 108 Critical episodes raised an alert, with **49 false alerts in 1,200 patient-hours** (about 4 per 100 patient-hours).

**Development results.** On the 30 held-out patients (17,696 readings, 1,173 Critical), which were looked at while choosing the model, the alert rule and the safety floor, recall was 0.972 for the model alone (precision 0.713, 0.79 false alarms per 100 Normal) and 40 of 41 episodes were alerted with 5 false alerts in 300 patient-hours. They are not an independent test, which is why the new patients were made.

## For whom it works less well
Recall for Critical of the system on the 120 new patients:

| Group | Patients | Critical readings | Recall for Critical |
|---|---|---|---|
| No diabetes | 71 | 1,824 | 0.991 |
| **Diabetes** | 49 | 1,002 | **0.940** |
| Low risk | 37 | 567 | 0.993 |
| **Medium risk** | 65 | 1,557 | **0.968** |
| **High risk** | 18 | 702 | **0.969** |

Patients with diabetes are the clearest weak spot, as they were on the 30 development patients (0.947 there, with the safety floor).

## When a sensor stops working
On the 30 development patients, with one core sensor dead for 10 hours, recall stays between **0.905 and 0.967**. False alarms rise most when SpO2 is missing (3.25 per 100 Normal readings). Before ADR 4, a dead blood pressure sensor caused 74 false alarms per 100 Normal readings.

## Known weak spots and limits
- **The labels come from my own points rule**, modelled on NEWS2, applied to simulated true values. The model learns that rule, not real patient outcomes, and has not been checked by clinicians.
- **Lower recall for patients with diabetes** (0.940), and for Medium and High risk patients (0.968 and 0.969) than for Low risk (0.993), as above. All of these are simulated results.
- **No skin-tone effect is simulated.** Real pulse oximeters over-estimate oxygen in people with darker skin (DHSC, 2024), so a real deployment could miss low SpO2 in those patients. This model cannot show or correct that.
- **Not tested:** two sensors failing at once, glucose sensor failures, or patients outside the simulated ranges.

## Human oversight
- Alerts need confirmation (2 Critical readings in a row), and only one alert is sent per episode, to limit alarm fatigue (ADR 3).
- The dashboard shows **why** a reading is Critical and **how sure** the model is, and always shows the raw trend charts, so a quiet screen is never the only evidence.
- Clinicians acknowledge alerts; unacknowledged alerts are escalated after 5 minutes; every action is in the audit log.

## References
- DHSC (2024) *Equity in medical devices: independent review*. London: Department of Health and Social Care.
- Mitchell, M. et al. (2019) 'Model cards for model reporting', *Proceedings of the Conference on Fairness, Accountability, and Transparency (FAT\* '19)*, pp. 220–229.
- Royal College of Physicians (2017) *National Early Warning Score (NEWS) 2*. London: RCP.
