# ADR 4: Train the model on long sensor dropouts

**Status:** accepted (changes how the model chosen in ADR 2 is trained; the model type and threshold stay the same)
**Date:** 30 November 2026

## Context
Requirement 9 asks that missing readings are handled "without false or missing alerts". The model from ADR 2 had learned from short gaps only: one vital missing in 1.5% of readings, and the whole sensor quiet for 3 to 12 minutes. The Week 11 testing guidance asks for recall "when SpO2 drops out", so I built a scorecard (`python -m tools.scorecard`) that removes one sensor from every reading of the 30 test patients, as if it sent nothing for 10 hours.

It found a real problem. With the blood pressure sensor dead, the model called **74 of every 100 Normal readings Critical**. Its recall of 1.000 only looked perfect because it was calling almost everything Critical. A clinician would have had **61 false alerts** in 300 patient-hours, against 4 with all sensors working. A dead heart-rate sensor gave 55 false alerts, and a dead SpO2 sensor dropped recall to 0.828.

## Options
1. **Leave the model and state the limit.** No work, but the system fails R9 whenever one sensor dies.
2. **Stop classifying when a core vital is missing.** Safe against false alarms, but a patient with a dead SpO2 sensor and a falling blood pressure would get no alert at all.
3. **Train on long dropouts (chosen).** For each of the four core sensors (SpO2, heart rate, blood pressure, temperature), copy a random quarter of the learning patients with that sensor missing for the whole time, keep their labels (the patient is just as ill), and train on the originals plus the copies. Copies keep their patient's ID for cross-validation, so a patient and its copy are never on different sides.

## Decision
Option 3, in `src/svitals/training.py` (`with_sensor_dropouts`, `train_final`). Model type (gradient boosting) and threshold (Critical if P >= 0.05) are unchanged. Docker and the automatic retraining build the same model.

## Consequences
Measured on the same 30 held-out patients (`docs/results/scorecard.md`); development results, see the note at the end:

| Sensor | Recall, before → after | False alarms per 100 Normal, before → after | Alerts: episodes found (of 41), before → after | False alerts, before → after |
|---|---|---|---|---|
| all working | 0.969 → 0.972 | 0.74 → 0.79 | 40 → 40 | 4 → 5 |
| SpO2 dead | 0.828 → 0.967 | 0.76 → 3.25 | 39 → 41 | 5 → 24 |
| heart rate dead | 0.988 → 0.918 | 7.24 → 1.73 | 40 → 38 | 55 → 19 |
| blood pressure dead | 1.000 → 0.905 | 74.13 → 3.04 | 41 → 41 | 61 → 17 |
| temperature dead | 0.941 → 0.965 | 0.59 → 0.73 | 40 → 40 | 6 → 10 |

- **Better:** every dropout case now reaches my target (recall at least 0.90). False alerts over the four dropout cases fall from 127 to 70; the worst case falls from 61 to 17. Recall for patients with diabetes rises from 0.893 to 0.912. On 60 other patients recall is 0.950 (was 0.947).
- **Worse:** with a dead SpO2 sensor, false alerts rise from 5 to 24, and with a dead heart-rate sensor 3 episodes are missed instead of 1. With all sensors working, false alarms rise slightly (0.74 to 0.79 per 100 Normal).
- **Still open:** two sensors failing at once is not tested; glucose dropouts are not tested; the alert rule could also tell the clinician which sensor is down, so a missing vital is never mistaken for a normal one. The dashboard already shows a sensor as offline when no readings arrive at all.
- A new automatic test (`tests/test_sensor_dropouts.py`) fails if any dead sensor gives 5 or more false alarms per 100 Normal readings or recall below 0.90. It fails on the old model and passes on the new one.

> **Note (3 December 2026).** The 30 patients used here were also used to choose the model (corrected in ADR 2), so these are development results, not an independent test. The frozen system, with this decision in it, was later run once on 120 new patients: 104 of 108 Critical episodes alerted, 49 false alerts in 1,200 patient-hours (`docs/results/independent_evaluation.md`).
