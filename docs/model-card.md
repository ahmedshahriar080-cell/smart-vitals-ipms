# Model card: Smart Vitals deterioration model

A short, honest description of what the model is for, how well it works, for whom, and where it fails, following the idea of model cards (Mitchell et al., 2019). Numbers come from [`results/scorecard.md`](results/scorecard.md); the reasons for each choice are in the decision records [`adr/`](adr/).

| | |
|---|---|
| **What it is** | A gradient boosting classifier (scikit-learn `HistGradientBoostingClassifier`) that labels each reading **Normal, Warning or Critical**. It says Critical when its probability of Critical reaches **0.05** (ADR 2). In the live system its answer is never lower than the points rule on the measured reading (a safety floor: recall 0.981 instead of 0.972 on the test patients) |
| **Inputs** | Heart rate, SpO2, blood pressure, temperature and glucose (glucose only for patients with diabetes); the patient's risk group and diabetes; and a short memory of the last 5 readings (14 inputs). Missing values are allowed |
| **Trained on** | 120 simulated patients, plus copies of some of them with one sensor dead for the whole time (ADR 4). Trained 30 November 2026 |
| **Version** | `models/model.joblib` with `models/model.json` |

## Intended use
- **Use:** flag possible deterioration in adults monitored at home, so that a **clinician reviews the patient**. It is decision support: the clinician decides. It is a teaching prototype, **not a medical device**.
- **Not for:** diagnosis or treatment decisions; real patients (it has never seen real data); children or pregnant women (the labels follow NEWS2-style adult ranges); patients without a working wearable and phone.

## How well it works
Tested on **30 simulated patients it never saw** (17,696 readings, 1,173 truly Critical):

| Measure | Value |
|---|---|
| Recall for Critical (Critical readings caught) | **0.972** (target: at least 0.90) |
| Precision for Critical | 0.713 |
| F1 (macro) | 0.830 |
| Accuracy | 0.944 |
| Critical readings missed | 33 of 1,173, and every one was called Warning, none Normal |
| False alarms | 0.79 per 100 Normal readings |
| On 60 brand-new patients | recall for Critical 0.950 |

With the alert rule (2 Critical readings in a row, or one at least 90% sure), 40 of 41 Critical episodes raised an alert, with 5 false alerts in 300 patient-hours.

## For whom it works less well

| Group | Patients | Recall for Critical |
|---|---|---|
| No diabetes | 20 | 0.994 |
| **Diabetes** | 10 | **0.912** |
| Low risk | 7 | 0.959 |
| Medium risk | 14 | 0.991 |
| **High risk** | 9 | **0.943** |

The groups are small: for patients with diabetes, one reading moves recall by 0.3 points, so these numbers are a warning sign, not a precise measurement.

## When a sensor stops working
With one core sensor dead for 10 hours, recall stays between **0.905 and 0.967**. False alarms rise most when SpO2 is missing (3.25 per 100 Normal readings). Before ADR 4, a dead blood pressure sensor caused 74 false alarms per 100 Normal readings.

## Known weak spots and limits
- **The labels come from my own points rule**, modelled on NEWS2, applied to simulated true values. The model learns that rule, not real patient outcomes, and has not been checked by clinicians.
- **Lower recall for patients with diabetes and high-risk patients**, as above.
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
