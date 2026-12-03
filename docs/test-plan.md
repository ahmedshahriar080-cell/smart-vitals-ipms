# Test plan (Output 4)

One test case for each requirement in [`requirements-checklist.md`](requirements-checklist.md): what I did, what should happen, what happened, and the evidence. Each case is also checked by an automatic test in `tests/`.

| ID | Requirement | What I do | Expected | Result and evidence | Pass? |
|---|---|---|---|---|---|
| T1 | R2 | Run the simulator for 10 patients for 10 minutes | 100 readings stored | 100 readings stored (`test_t1_ten_patients_ten_minutes_gives_100_readings`). Live run: 1,251 messages for 10 patients. Screenshot 01 | Pass |
| T2 | R3 | Notebook 01 Step 7 on unseen patients | Recall for Critical at least my target | Recall for Critical 0.972 on 30 unseen patients (target 0.90), 0.950 on 60 brand-new patients (`test_t2_...`, `docs/results/scorecard.md`). Screenshot 09 | Pass |
| T3 | R4 | Send one Critical reading for patient P001 | One alert to P001's clinician, with patient ID, vitals and timestamp | One alert with patient ID, vitals and time (`test_t3_...`). Screenshot 03 | Pass |
| T4 | R5 | Clinician A asks for a patient of clinician B | Refused (e.g. HTTP 403) | Refused with HTTP 403, in the API and the dashboard (`test_t4_...`). The door check tries 34 ways in as the wrong person: all refused, and 22 refused attempts written to the audit log (`docs/results/try_the_doors.md`). Screenshots 04 and 11 | Pass |
| T5 | R6 | Ask for P001's history | All readings and alerts, in time order | Readings and alerts returned oldest first (`test_t5_...`). Screenshot 02 | Pass |
| T6 | R8 | Open P001 on the dashboard | Trend chart of each vital sign | Login needed; one trend chart per vital sign (`test_t6_...`). Screenshot 02 | Pass |
| T7 | R9 | One reading arrives with a vital missing (sensor dropout) | No crash, no false alert | No crash and no false alert; the model still answers (`test_t7_...`). With one sensor dead for hours, recall stays at 0.905 or more and false alarms under 5 per 100 Normal (`test_a_dead_sensor_...`, ADR 4). Screenshot 07 | Pass |
| T8 | R9 | A reading arrives 5 minutes late | Stored in the right time order, no duplicate alert | Stored in time order, no second alert; a late Critical still alerts if none was raised (`test_t8_...`, `test_t8b_...`). Screenshot 07 | Pass |
| T9 | R9 | An impossible value arrives (e.g. heart rate 250) | Flagged as a sensor error, no Critical alert | Flagged as a sensor error, status not Critical (`test_t9_...`). Screenshot 07 | Pass |
| T10 | R9 | The same message arrives twice (MQTT QoS 1) | One alert only (Week 7: idempotency) | One reading and one alert (`test_t10_...`); the simulator reports duplicates ignored. Screenshot 08 | Pass |
| T11 | R10 | Change the threshold for P001 only | Alerts change for P001, not for other patients | P001 turns Critical at SpO2 95; P003 with the same reading does not (`test_t11_...`). On the dashboard: a limit set for P004, recorded in the audit log. Screenshots 05 and 06 | Pass |
| T12 | R11 | `docker compose up` on a clean machine | All services start; the API answers | All 3 containers start and the dashboard works at localhost:8000 (24 Nov 2026; `test_t12_...`). Screenshot 10 | Pass |
| T13 | R9 | A phone whose clock is a year ahead sends a reading | Refused, and the patient's later readings and alerts work normally | Refused with HTTP 400 *measured_at is in the future*; the next readings are not out of order and still alert; a 90-second clock difference is accepted (`test_a_reading_from_a_device_whose_clock_runs_ahead_...`, 2 Dec 2026) | Pass |
| T14 | R6, R4 | The admin deletes data older than 30 days while one old alert is acknowledged and one is still open | No crash; the acknowledged alert goes, the open one and its reading stay | Purge answers 200, deletes 1 alert, keeps the open one and its reading, clears old failed logins; `days: true` is refused (`test_purge_keeps_open_alerts_...`, 2 Dec 2026) | Pass |
| T15 | R5, R7 | Start the system with the `change-me` example keys; open a page | The system refuses to start; pages cannot be shown inside another site | API, dashboard and seed refuse the example values; every page sends `X-Frame-Options: DENY` and a content security policy (`test_placeholder_keys_...`, `test_pages_cannot_be_framed_...`, 2 Dec 2026) | Pass |

All 69 automatic tests passed on 30 November 2026 (`python -m pytest`, screenshot 08). On 2 December three more were added (the safety floor; a missing vital marked on the score; escalation with no page open and the first acknowledgement kept), and all 72 pass. The project audit the same day added five more (T13 to T15 and bad query values), and all 77 pass. The Ward Overview on 3 December added one more (one selected patient, from that patient's own data), and all 78 pass. Screenshots are in `docs/screenshots/`.

Run the automatic tests with `python -m pytest`.
