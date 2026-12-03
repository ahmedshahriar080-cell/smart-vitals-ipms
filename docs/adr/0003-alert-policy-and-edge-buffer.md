# ADR 3: Confirmed alerts, one per episode; the phone buffers and sends oldest first

**Status:** accepted
**Date:** 11 November 2026

## Context
ADR 2's model catches almost every Critical reading but calls many readings Critical. Requirement 4 says a Critical reading must alert the clinician; requirement 9 says no false and no missing alerts when readings are missing or late; requirement 11 asks for a justified edge and cloud split. Two questions follow: when does a Critical reading become an alert, and what does the patient's phone do when the home network is down? Source for every number: `notebooks/03_alert_policy_and_outage.ipynb`.

## Options considered

**Alert policy** (30 held-out patients, 10 hours each, 41 true Critical episodes; development results, see the note under Evidence):

| Policy | Alerts sent | Episodes found | False alerts | Alerts over 10 min old when the episode began |
|---|---|---|---|---|
| A every Critical reading | 1,584 | 41 of 41 | 127 | 0 |
| B first Critical, one per episode | 48 | 41 of 41 | 11 | 12 |
| C confirmed, one per episode (mine) | 39 | 40 of 41 | 4 | 11 |
| D three in a row, one per episode | 38 | 40 of 41 | 3 | 9 |

**Network outage of 30 minutes** (12 patients whose episode starts during it, replayed through the real API):

| Design | Readings lost | Patients alerted | Median delay added (min) | Median seconds after the network returns |
|---|---|---|---|---|
| no outage | 0 | 12 of 12 | 0.0 |  |
| cloud only | 360 | 10 of 12 | 16.0 | 180.0 |
| edge buffer, oldest first | 0 | 12 of 12 | 16.1 | 7.0 |
| edge buffer, Critical first | 0 | 11 of 12 | 16.0 | 0.5 |

## Decision
1. **Alert policy C:** an alert needs two Critical readings in a row, or one the model is at least 90% sure of. One alert per episode: no new alert until 10 non-Critical readings in a row. An alert nobody acknowledges is escalated to the admins after 5 minutes.
2. **Edge buffer, oldest first:** the phone keeps readings while the network is down and sends them in time order when it returns. The phone also runs the points rule itself, so it can warn the patient with no network. The model, the history and the dashboard stay in the cloud.

## Evidence
- Alerting on every Critical reading would send 1,584 alerts for 41 episodes (52.8 per patient in 10 hours). Policy C sends 39 and still finds 40 of 41; it has 4 false alerts against 11 for "first Critical reading".
- Without a buffer, 360 readings are lost and 2 of 12 patients never get an alert. With the buffer, 0 are lost and all 12 are alerted, a median of 7.0 seconds after the network returns.
- **I first built "Critical first" and rejected it.** It was faster (0.5 s against 7.0 s) but 1 patient (P074) got no alert: a reading that jumps the queue makes the rest of the backlog arrive out of order, and the API does not raise a new alert from an out-of-order Critical reading more than 15 minutes old.
- The phone's own rule warned in 12 of 12 episodes with no network at all.

> **Note (3 December 2026).** The 30 patients used here were also used to choose the model (corrected in ADR 2), so these are development results, not an independent test. The frozen system, with this decision in it, was later run once on 120 new patients: 104 of 108 Critical episodes alerted, 49 false alerts in 1,200 patient-hours (`docs/results/independent_evaluation.md`).

## Consequences
- **Better:** 98% fewer alerts than the literal reading of requirement 4, no readings lost in an outage, and every Critical reading is still stored and shown in red on the dashboard.
- **Worse:** policy C missed 1 episode of 41 (it lasted 1 minute), and an alert can come 1 minute later than with "first Critical reading".
- **Worse:** in 11 episodes the alert was already more than 10 minutes old when the patient became truly Critical (the oldest 72 minutes), and the system sends no reminder. A reminder for alerts that stay open is the next improvement.
- **Limit:** during an outage no design reaches the clinician; the alert waits for the network (a median of 16.1 minutes here). That needs a second path such as SMS, which I have not built. The cloud marks a sensor offline after 5 minutes of silence.
- **Limit:** one simulated outage, 12 patients, and an assumed upload speed of half a second per reading.
