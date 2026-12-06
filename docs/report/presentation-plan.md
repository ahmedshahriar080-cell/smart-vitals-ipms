# Presentation and demonstration plan (Output 6, LO4)

Ten minutes, live. Rehearse with a timer, and have the recorded demo video ready.

| Minutes | Slide | What | Show |
|---|---|---|---|
| 0.8 | 1 Introduction | MedLink's problem, the aim, and the simulated-prototype scope | Title slide |
| 1 | 2 System architecture | Edge (simulated sensors and phone), API, database, dashboard, three Docker containers | Architecture diagram |
| 1 | 3 Machine learning | Simulated data, model comparison, why gradient boosting | Three model cards |
| 1.2 | 4 Implementation | Ward Overview, alerts, one alert per episode, acknowledgement and escalation | Dashboard screenshot |
| 1.7 | 5 Testing and evaluation | Independent test on 120 new patients, 79 tests; sensor dropouts, network outage, alert reduction | Confusion matrix |
| 1 | 6 Security, ethics and privacy | Login, roles, privacy, fairness, human oversight, known gaps | Six cards |
| 0.8 | 7 Sustainability and technical decisions | Carbon estimate and the main trade-offs | Carbon chart |
| 0.7 | 8 Limitations and future work | Simulated data, no clinical validation, next steps | Two lists |
| 2.5 | 9 Conclusion and demonstration | Findings, then the recorded demo video | Video |
| 0.3 | 10 Thank you | Close | Closing slide |

The deck has exactly 10 slides, with speaker notes, following the brief's order: introduction, architecture, machine learning, implementation, testing, security and ethics, sustainability and decisions, limitations and future work, conclusion and demonstration. Slide 9 plays the recorded demo video (about 2 of the 10 minutes), which the presenter inserts into the slide before presenting; the steps below are what the video should show, and can also be run live.

## The live demo, step by step (2 to 4 minutes; do the first three steps if short of time)

Before, on the day: about 15 minutes before the demo, start fresh with `docker compose down -v` then `docker compose up -d` (clean data: 2 hours of history, then 12 hours of live readings). Chrome on `localhost:8000`, signed in as dr_khan; a second terminal open in the project folder.

1. **Readings arrive.** Show the Ward Overview: 5 of 5 sensors streaming, the clock updating every 5 seconds, and the dot beside each patient's ID (red act now, amber watch, blue stable). Click two or three IDs: each patient's vitals, score and chart change at once, from their own data. Point to the **ward summary** on the right: it describes the ward in words, written by fixed rules from the same numbers (no AI).
2. **Critical → alert.** In the terminal: `python -m tools.demo critical`. Within 5 seconds a pop-up appears, P005's dot turns red, and the alert appears under **Open alerts** with a countdown and **Acknowledge**. Click **Open patient** in the pop-up: P005 says *1 alert waiting*. Click **1h**: the chart has a red line where the alert was raised. (The vital tiles show the latest reading, so they go back to normal when the next simulated reading arrives about 5 seconds later; the alert stays until someone acknowledges it.) Then click **Acknowledge**: every count drops by one together.
3. **Dropout, no false alert.** `python -m tools.demo dropout`. Click **P006**, then *Full record and history*: the reading is at the top of *Sensor problems handled* (`missing:spo2`), the recent readings show `–` for SpO2, and the alerts box says *No alerts for this patient*. Do this within a minute: the simulator sends a reading every 5 seconds, so the row moves down.
4. **Wrong clinician refused.** Go to `localhost:8000/patient/P002` (dr_obi's patient): refused. Then say that the door check proves it 34 of 34 times (screenshot 11).
5. **Every patient, and a limit for one** (if time): open **Patient List** in the sidebar: one card per patient, most urgent first. On P005's full record, set SpO2 *Warning below* to 94 and save; or click **Export CSV** under *Quick actions*: the CSV holds only Dr Khan's 5 patients, and the export is in the audit log.

If P005 already has an open alert, the tool says so: acknowledge it, or run `python -m tools.demo critical P006`. If a live run fails, play the demo video on slide 9.

**Questions to prepare for:** Why this model? Why this edge/cloud split? What happens when the network drops? How do you know an alert is not missed? Is any real patient data used?
