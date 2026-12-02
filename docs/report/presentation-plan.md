# Presentation and demonstration plan (Output 6, LO4)

Ten minutes, live. Rehearse with a timer, and have a recorded demo ready in case something fails on the day.

| Minutes | What | Show |
|---|---|---|
| 1 | MedLink's problem and your system in one sentence | Title slide |
| 2 | Architecture and your two key decisions | Diagram, ADRs |
| 4 | **Live demo:** readings arrive; a Critical reading raises an alert; a clinician cannot see another clinician's patient; a dropped reading causes no false alert; a threshold changed for one patient | The running system |
| 2 | Results: model metrics on unseen patients, test results | Confusion matrix, test table |
| 1 | Ethics, limitations, what you would do next | One slide |

## The live demo, step by step (4 minutes)

Before, on the day: about 15 minutes before the demo, start fresh with `docker compose down -v` then `docker compose up -d` (clean data: 2 hours of history, then 12 hours of live readings). Chrome on `localhost:8000`, signed in as dr_khan; a second terminal open in the project folder.

1. **Readings arrive.** Show the ward board: 5 of 5 sensors streaming, the clock updating every 5 seconds. Point to the **ward summary** on the right: it describes the ward in words, written by fixed rules from the same numbers (no AI).
2. **Critical → alert.** In the terminal: `python -m tools.demo critical`. Within 5 seconds P005 pops up, its card gets a solid red frame (*Act now*) and its score jumps and the alert bar at the top shows it with a countdown and **Acknowledge**. Open P005: the vital cards in colour, the health status says *Needs a clinician now*. Acknowledge the alert.
3. **Dropout, no false alert.** `python -m tools.demo dropout`. Open P006: SpO2 shows `–`, the problem is listed under *Sensor problems handled*, and no alert.
4. **Wrong clinician refused.** Go to `localhost:8000/patient/P002` (dr_obi's patient): refused. Then say that the door check proves it 34 of 34 times (screenshot 11).
5. **A limit for one patient** (if time): on P005's page, set SpO2 *Warning below* to 94 and save. Or click **Export CSV** under *Quick actions* (or open **Records** in the sidebar): the CSV holds only Dr Khan's 5 patients, and the export is in the audit log.

If P005 already has an open alert, the tool says so: acknowledge it, or run `python -m tools.demo critical P006`. If anything fails, play the 2-minute backup recording.

**Questions to prepare for:** Why this model? Why this edge/cloud split? What happens when the network drops? How do you know an alert is not missed? Is any real patient data used?
