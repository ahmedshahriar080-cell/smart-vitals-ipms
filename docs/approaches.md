# Comparing approaches (Output 1, LO1)

Two decisions are compared with my own measurements: which model labels the readings, and where the processing happens. The full reasoning is in the decision records ([ADR 2](adr/0002-model-and-threshold.md), [ADR 3](adr/0003-alert-policy-and-edge-buffer.md)).

**Which patients each number comes from.** The 150 simulated patients were split once by patient: 120 **learning** patients and 30 **held-out** patients. *Validation* numbers are out-of-fold predictions of the learning patients (4 folds; each patient is predicted by a model that never saw them). They are the only numbers used to choose. The 30 held-out patients were never trained on, but until 3 December 2026 their results were used to choose the model and to judge the alert rule, so they are **development** results. The **independent** result comes from 120 new patients, simulated after every decision was frozen and used once ([`results/independent_evaluation.md`](results/independent_evaluation.md)).

## Comparison 1: which model?
The recall target is 0.90. Each model's Critical threshold was chosen on validation: the highest threshold that catches at least 93% of Critical readings there (the target plus a safety margin), or the lowest threshold tried (0.05) if none does. Random forest (0.21) and logistic regression (0.13) reached the margin; gradient boosting did not, so it uses 0.05 and caught 92.5%, above the 0.90 target.

| Criterion | A: Logistic regression | B: Random forest | C: Gradient boosting |
|---|---|---|---|
| Recall for Critical, validation (used to choose) | 0.931 | 0.932 | 0.925 |
| False alarms per 100 Normal, validation (used to choose) | 13.16 | **0.45** | 0.48 |
| F1 (macro), validation | 0.429 | 0.817 | 0.825 |
| Recall for Critical, 30 held-out patients (development) | 0.939 | 0.982 | 0.969 |
| False alarms per 100 Normal, 30 held-out patients (development) | 20.70 | 0.87 | 0.74 |
| Can a clinician see why it decided? | Partly: one weight per input | No: hundreds of trees | No: many small trees |
| Size and speed (could it run on the edge?) | 3 KB, 1.1 ms per 1,000 readings | 5,486 KB, 11.0 ms | **444 KB** as compared (the deployed file, also trained on sensor dropouts, is 463 KB), 9.1 ms (speeds vary a little between runs) |

Also measured: the points rule on the measured values, with no model, caught only 0.802 of Critical readings on the held-out patients, because sensor noise moves single readings across its bands. The always-Normal baseline caught none.

**Decision and justification:** **gradient boosting**, Critical when P(Critical) is at least 0.05.

- Logistic regression is the easiest to explain, but it reaches the recall target only by calling about 13 of every 100 Normal readings Critical on validation. That would cause alarm fatigue.
- Random forest and gradient boosting both reach the target on validation, with almost the same false alarms: 0.45 and 0.48 per 100 Normal readings, a difference of 0.03.
- **Tie rule:** results within 0.1 false alarms of the best count as a tie, and a tie goes to the smaller model. Gradient boosting's file is about 12 times smaller (444 KB against 5,486 KB, both trained the same way for the comparison), so it needs less storage and energy and starts faster. That suits a lightweight deployment, and possibly a future model on the phone.
- **Honesty note:** my first version chose by the held-out patients' results. The tie rule was set on 3 December 2026, after I had seen the validation numbers (never the held-out ones), to correct that.
- Neither tree model explains itself. The system therefore shows each alert's reasons from the points rule (which vitals were out of range, and by how many points), and the patient page shows how sure the model is (Géron, 2022; Kelleher, Mac Namee and D'Arcy, 2020).

**Independent result of the choice** (120 new patients, frozen system with the safety floor, run once):
- Recall for Critical: **0.973**. The model alone: 0.952.
- False alarms: 0.34 per 100 Normal readings.
- Precision for Critical: 0.637.
- Critical episodes alerted: 104 of 108, with 49 false alerts in 1,200 patient-hours.

## Comparison 2: where does the processing happen?
Measured in notebook 03 by replaying a 30-minute network outage through the real API, with 12 patients whose Critical episode starts during it ([`results/alert_policy_and_outage.md`](results/alert_policy_and_outage.md)).

| Criterion | Edge only (phone) | Cloud only | Split (my design) |
|---|---|---|---|
| Time from a Critical reading to an alert | The phone's rule warns on that reading, but no clinician is told | With a network: on the second Critical reading in a row (one reading later; 5 s apart in the live demo). After the outage: a median of 180 s after the network returns, and 2 of 12 patients were never alerted | With a network: the same. After the outage: a median of 7 s after the network returns, and 12 of 12 patients were alerted |
| Works when the network drops (R9) | Yes, for the patient only | No: 360 readings were lost | Yes: the phone kept every reading (0 lost), and its points rule warned the patient in 12 of 12 episodes with no network |
| Privacy: what raw data leaves the patient | Nothing, but the clinician sees nothing either | Every reading | Every reading, sent with a device key; the dashboard shows each clinician only their own patients |
| Battery, cost and carbon | The model would run on every phone | One server for every patient: about 1.61 g CO2e per patient-day (`results/carbon.md`) | The same server; the phone only runs the light points rule and keeps readings |
| Ease of updating the model | Hard: an app update on every phone | Easy: one place | Easy: the model lives on the server; only the simple rule is on the phone |

**Decision and justification:** **split processing.** The phone keeps readings while the network is down and sends them oldest first. It also runs the points rule, so it can warn the patient with no network. The server runs the model, which needs each patient's recent history, and the alert rule, and it holds the access rules in one place (Shi et al., 2016; Tanenbaum and Van Steen, 2007).

I also tested sending Critical readings first when the network returns. It was faster (a median of 0.5 s against 7 s), but 1 of 12 patients got no alert, because a reading that jumps the queue makes the rest of the backlog arrive out of order. I rejected it (ADR 3).

**Limits.** Everything here is simulated. The outage test uses 12 patients and one outage length, and the independent model result comes from the same simulator as the training data. Real patients, real sensors and real networks still need to be tested.
