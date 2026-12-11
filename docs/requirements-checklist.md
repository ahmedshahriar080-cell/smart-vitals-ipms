# Requirements checklist

Every requirement and required output from the assessment brief, in the brief's own order, with where it is built in this system and the test that proves it. Test IDs (T1 to T15) are in [`test-plan.md`](test-plan.md); screenshots are in [`screenshots/`](screenshots/). The wording is a summary: the brief is the authority.

## The system (rules and requirements)

| ID | The brief requires | Where in my system | Test (from `test-plan.md`) | Done |
|---|---|---|---|---|
| R1 | Patients grouped into Low, Medium and High risk, from their condition(s) and history | `src/svitals/risk.py`: points for conditions, age 65+ and hospital admissions give Low, Medium or High; shown as a Low, Medium or High tag on each patient card | Automatic tests `test_r1_...`; screenshot 01 | [x] |
| R2 | Sensor readings ingested continuously for each patient through an IoT-style feed (simulation is allowed) | `simulator/` (sensors and the phone) sends readings to the API's `/ingest` endpoint | T1; screenshot 01 | [x] |
| R3 | A machine learning model classifies each reading (or sequence of readings) as Normal, Warning or Critical | Gradient boosting model trained in `src/svitals/training.py`, saved in `models/`; choice explained in `docs/adr/0002`, trained on sensor dropouts in `docs/adr/0004`; results in `docs/results/scorecard.md` | T2; screenshot 09 | [x] |
| R4 | A Critical reading triggers an automated alert to the assigned clinician, with patient ID, the vitals and a timestamp | Alert rule in `src/svitals/alerts.py` (2 Critical in a row, or the model 90% sure), used by `app/api.py`; shown on the Alerts page, in the Ward Overview's open alerts with a countdown to escalation, and as a pop-up when a new one arrives | T3; screenshot 03 | [x] |
| R5 | Data stored securely and access-controlled: clinicians see only their own patients; a patient view (if built) shows only that patient | Login token (`app/security.py`) and role checks in `app/api.py`: clinicians only get their own patients, the patient role only their own data | T4, door check (`docs/results/try_the_doors.md`); screenshots 04 and 11 | [x] |
| R6 | A history of readings and alerts is kept for each patient, for trends over time | SQLite database (`app/db.py`) keeps every reading and alert per patient | T5; screenshots 02 and 03 | [x] |
| R7 | Data protection and confidentiality respected (e.g. UK GDPR); no real patient data at any stage | Hashed passwords, lockout after 5 failed logins, `.env` kept off GitHub, audit log, purge of old data; all data is simulated | Automatic tests `test_secrets_...` and `test_no_real_patient_data_...`; screenshot 06 | [x] |
| R8 | Vital-sign trends shown over time (dashboard charts) | `dashboard/app.py` draws one trend chart per vital sign (1, 6 or 12 hours), redrawn every minute; the latest reading on the patient page updates every 5 seconds | T6; screenshot 02 | [x] |
| R9 | Missing, delayed or anomalous readings handled gracefully, without false or missing alerts | `src/svitals/cleaning.py` flags missing and impossible values, `src/svitals/alerts.py` ignores single glitches, the API ignores duplicates and orders late readings, `simulator/edge.py` buffers during outages; the model is trained on long sensor dropouts (ADR 4) | T7, T8, T9, T10, `test_a_dead_sensor_...`; screenshot 07 | [x] |
| R10 | An admin or clinician view to set alert thresholds for each patient | Alert limits box on the patient page, saved through the API (`/patients/<id>/thresholds`) | T11; screenshot 05 | [x] |
| R11 | An architecture that uses emerging-technology principles (edge/cloud split, APIs, microservices, containers), with choices justified | Edge (phone), API and dashboard as separate services in Docker containers (`docker-compose.yml`); reasons in `docs/adr/` | T12; screenshot 10 | [x] |

## What you hand in (required outputs)

| ID | The brief requires | Outcome | Where | Done |
|---|---|---|---|---|
| Output 1 | A critical evaluation of at least two approaches (e.g. model types, or edge versus cloud), justifying your choice | LO1 | `docs/approaches.md` (three models; edge, cloud and split, with measurements), report section 2, ADR 2 and 3 | [x] |
| Output 2 | A working IPMS: IoT-style ingestion, a trained and evaluated model, a clinician dashboard, in an appropriate architecture | LO2 | repository, demo | [x] |
| Output 3 | The ethical, security, privacy, sustainability and societal implications, and how your design addresses them | LO3 | `docs/ethics-security-checklist.md` (all five, with a hazard log), `docs/results/carbon.md`, report | [x] |
| Output 4 | Thorough testing, including model metrics (accuracy, precision, recall, F1, confusion matrix), with screenshots and test cases | | `docs/test-plan.md` (T1 to T15), `docs/results/` (including `independent_evaluation.md` and two confusion matrices), screenshots 01 to 11 | [x] (see the note below) |
| Output 5 | A professional technical report with Harvard referencing: design, data and model decisions, assumptions, testing, limitations | LO3, LO4 | The report (Word and PDF, handed in on its own); outline and references in `docs/report/` | [x] |
| Output 6 | A 10-minute presentation and demonstration of your working system | LO4 | Slides, `docs/report/presentation-plan.md` | [ ] ready, not yet given |

**Status on 3 December 2026.** Outputs are ticked only where the evidence is in place.
- **Output 4:** screenshots 09 (the independent results) and 10 (the final version running in Docker on my computer, 5 December 2026) are in the folder.
- **Output 6:** the presentation and demonstration were given on 7 December 2026: 10 slides with an embedded demo video recorded from the running system (docs/report/presentation-plan.md).
