# Presentation and demonstration plan (Output 6, LO4)

Ten minutes, live. Rehearse with a timer, and have a recorded demo ready in case something fails on the day.

| Minutes | What | Show |
|---|---|---|
| 1 | MedLink's problem and your system in one sentence | Title slide |
| 2 | Architecture and your two key decisions | Diagram, ADRs |
| 4 | **Live demo:** readings arrive; a Critical reading raises an alert; a clinician cannot see another clinician's patient; a dropped reading causes no false alert; a threshold changed for one patient | The running system |
| 2 | Results: the independent test on 120 new patients (run once), test results | Confusion matrix, test table |
| 1 | Ethics, limitations, what you would do next | One slide |

## The live demo, step by step (4 minutes)

Before, on the day: about 15 minutes before the demo, start fresh with `docker compose down -v` then `docker compose up -d` (clean data: 2 hours of history, then 12 hours of live readings). Chrome on `localhost:8000`, signed in as dr_khan; a second terminal open in the project folder.

1. **Readings arrive.** Show the Ward Overview: 5 of 5 sensors streaming, the clock updating every 5 seconds, and the dot beside each patient's ID (red act now, amber watch, blue stable). Click two or three IDs: each patient's vitals, score and chart change at once, from their own data. Point to the **ward summary** on the right: it describes the ward in words, written by fixed rules from the same numbers (no AI).
2. **Critical → alert.** In the terminal: `python -m tools.demo critical`. Within 5 seconds a pop-up appears, P005's dot turns red, and the alert appears under **Open alerts** with a countdown and **Acknowledge**. Click **Open patient** in the pop-up: P005 says *1 alert waiting*. Click **1h**: the chart has a red line where the alert was raised. (The vital tiles show the latest reading, so they go back to normal when the next simulated reading arrives about 5 seconds later; the alert stays until someone acknowledges it.) Then click **Acknowledge**: every count drops by one together.
3. **Dropout, no false alert.** `python -m tools.demo dropout`. Click **P006**, then *Full record and history*: the reading is at the top of *Sensor problems handled* (`missing:spo2`), the recent readings show `–` for SpO2, and the alerts box says *No alerts for this patient*. Do this within a minute: the simulator sends a reading every 5 seconds, so the row moves down.
4. **Wrong clinician refused.** Go to `localhost:8000/patient/P002` (dr_obi's patient): refused. Then say that the door check proves it 34 of 34 times (screenshot 11).
5. **Every patient, and a limit for one** (if time): open **Patient List** in the sidebar: one card per patient, most urgent first. On P005's full record, set SpO2 *Warning below* to 94 and save; or click **Export CSV** under *Quick actions*: the CSV holds only Dr Khan's 5 patients, and the export is in the audit log.

If P005 already has an open alert, the tool says so: acknowledge it, or run `python -m tools.demo critical P006`. If anything fails, play the 2-minute backup recording.

**Questions to prepare for:** Why this model? Why this edge/cloud split? What happens when the network drops? How do you know an alert is not missed? Is any real patient data used?
