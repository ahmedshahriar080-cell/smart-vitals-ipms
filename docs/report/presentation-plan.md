# Presentation and demonstration plan (Output 6, LO4)

Ten minutes, live. Rehearse with a timer, and have a recorded demo ready in case something fails on the day.

| Minutes | Slide | What | Show |
|---|---|---|---|
| 1 | 1 Project introduction | MedLink's problem, the aim and objectives, and the simulated-prototype scope | Title slide |
| 1 | 2 System architecture | Edge (simulated sensors and phone), API, database, dashboard, three Docker containers | Architecture diagram |
| 1 | 3 Intelligent system and machine learning | Simulated data, model comparison, why gradient boosting | Model table |
| 2 | 4 Implementation and demonstration | Dashboard, alerts, sensor simulation and edge buffering; **live demo** (below) | The running system, backup video |
| 1.5 | 5 Testing and evaluation | 79 automated tests, 40 access checks, the independent test on 120 new patients, confusion matrix | Confusion matrix |
| 1 | 6 Security, ethics and privacy | Authentication, roles, privacy, fairness, human oversight | One slide |
| 1 | 7 Sustainability and technical decisions | Carbon estimate, trade-offs | One slide |
| 1 | 8 Limitations and future work | Simulated data, no clinical validation, next steps | One slide |
| 0.5 | 9 Conclusion and questions | Findings, conclusion, questions | One slide |

The deck has exactly 9 slides, with speaker notes. The live demo (about 2 minutes of the 10) sits on slide 4; the steps are below.

## The live demo, step by step (2 to 4 minutes; do the first three steps if short of time)

Before, on the day: about 15 minutes before the demo, start fresh with `docker compose down -v` then `docker compose up -d` (clean data: 2 hours of history, then 12 hours of live readings). Chrome on `localhost:8000`, signed in as dr_khan; a second terminal open in the project folder.

1. **Readings arrive.** Show the Ward Overview: 5 of 5 sensors streaming, the clock updating every 5 seconds, and the dot beside each patient's ID (red act now, amber watch, blue stable). Click two or three IDs: each patient's vitals, score and chart change at once, from their own data. Point to the **ward summary** on the right: it describes the ward in words, written by fixed rules from the same numbers (no AI).
2. **Critical → alert.** In the terminal: `python -m tools.demo critical`. Within 5 seconds a pop-up appears, P005's dot turns red, and the alert appears under **Open alerts** with a countdown and **Acknowledge**. Click **Open patient** in the pop-up: P005 says *1 alert waiting*. Click **1h**: the chart has a red line where the alert was raised. (The vital tiles show the latest reading, so they go back to normal when the next simulated reading arrives about 5 seconds later; the alert stays until someone acknowledges it.) Then click **Acknowledge**: every count drops by one together.
3. **Dropout, no false alert.** `python -m tools.demo dropout`. Click **P006**, then *Full record and history*: the reading is at the top of *Sensor problems handled* (`missing:spo2`), the recent readings show `–` for SpO2, and the alerts box says *No alerts for this patient*. Do this within a minute: the simulator sends a reading every 5 seconds, so the row moves down.
4. **Wrong clinician refused.** Go to `localhost:8000/patient/P002` (dr_obi's patient): refused. Then say that the door check proves it 34 of 34 times (screenshot 11).
5. **Every patient, and a limit for one** (if time): open **Patient List** in the sidebar: one card per patient, most urgent first. On P005's full record, set SpO2 *Warning below* to 94 and save; or click **Export CSV** under *Quick actions*: the CSV holds only Dr Khan's 5 patients, and the export is in the audit log.

If P005 already has an open alert, the tool says so: acknowledge it, or run `python -m tools.demo critical P006`. If anything fails, play the 2-minute backup recording.

**Questions to prepare for:** Why this model? Why this edge/cloud split? What happens when the network drops? How do you know an alert is not missed? Is any real patient data used?
