# Smart Vitals: Intelligent Patient Monitoring System

> A prototype for MedLink Community Health Trust that streams simulated vital signs from patients at home, classifies each reading as Normal, Warning or Critical with a machine-learning model, alerts the patient's clinician, and shows trends on a secure dashboard.

**Student:** Joy · **Module:** CMS22301 Intelligent Systems and Emerging Technologies · Ravensbourne University London · 2026

![The Ward Overview: the patient selector, one selected patient with vitals, score and trend chart, and the open alerts](docs/screenshots/01_ward_board.png)

## Scope and limits (read first)
- **Simulated devices.** The patient sensors and the patient's phone are **simulated software components** (`simulator/`). There are no physical medical devices and no native mobile app.
- **NEWS2-inspired scoring.** The points rule that labels the data and colours the dashboard is **NEWS2-inspired**. It is **not** an official or clinically validated implementation of NEWS2, and its bands are not clinically approved thresholds.
- **Simulated results are not clinical evidence.** All results come from simulated patients. Smart Vitals is a teaching prototype and **not a medical device**: it is not ready for diagnosis or treatment.

## What it does
Each simulated patient has simulated sensors for heart rate, blood oxygen (SpO2), blood pressure, temperature and, for patients with diabetes, glucose. A simulated phone sends one reading a minute to the system (the live demo speeds this up to one reading every 5 seconds). The model labels every reading; when a patient has two Critical readings in a row (or one the model is at least 90% sure of), their clinician gets **one alert per episode**, with the patient ID, the vital signs and the time. An alert nobody acknowledges within 5 minutes is escalated to the admins.

Clinicians see only their own patients: a security check tries 34 ways in as the wrong person, and all 34 are refused; 22 refused attempts are written to the audit log ([`docs/results/try_the_doors.md`](docs/results/try_the_doors.md)). The system is a prototype for teaching, uses only simulated data, and is not a medical device: the clinician decides.

## The dashboard: an observation chart
The design is modelled on the paper **NEWS2 observation chart** used in UK hospitals (the scoring is NEWS2-inspired, not official NEWS2): each vital sign is coloured by its points in the same NEWS2-inspired rule that labelled the training data (plain 0, light amber 1, amber 2, red 3). So the screen shows *why* a patient is flagged, not only *that* they are.

The demo ward has **6 patients**, never more: dr_khan looks after 5, dr_obi looks after P002 (so the access-control demo still works), and the admin sees all 6. The design is calm: three colours only, and amber or red appear only where something is wrong. The full design specification (colours with measured contrast, components, accessibility, breakpoints) is in [`docs/design-system.md`](docs/design-system.md).

The look is charcoal glass: a near-black page (like a hospital monitor) with frosted, slightly see-through panels, and only three colours, each with one meaning: **blue** for everything that is not an alarm, **amber** for watch and **red** for act now. On a quiet ward the screen is all blue, so anything amber or red needs a look. Earlier palettes are kept in `docs/themes/` as a record of what was tried; only the monochrome blue one can replace the current theme as it is (see [`docs/design-system.md`](docs/design-system.md)). Critical is never shown by colour alone: it always comes with its word, its score and its alert. Status colours (blue Normal, amber Warning, red Critical) and NEWS2 point colours (amber for 1 and 2, red for 3) always mean the same thing. All of the dashboard's colours are in one file, [`dashboard/templates/_theme.html`](dashboard/templates/_theme.html).

| Page | What it shows, in one sentence |
|---|---|
| **Ward Overview** | One screen, updated every 5 seconds without reloading, that answers *who needs me now?* without clutter. Four summary cards (patients, open alerts, warning, critical); a **patient selector** with every patient's ID and a status dot (red: act now, amber: watch, blue: stable, grey: sensor offline); and **one selected patient** at a time: the model's decision, alerts waiting, age, conditions and risk, the NEWS2-inspired **score** in a ring (dashed when a vital is missing, so the real score may be higher), the five vitals with their change since about an hour ago (a vital is tinted only when it scores points), and one vital's **trend chart** with tabs (heart rate, blood pressure, SpO2, temperature, and glucose where it is monitored) and 1, 6 or 12 hours, in UTC. Clicking another ID changes all of it at once, from that patient's own data; the choice stays in the address, so a refresh keeps it. On the right, at the top, the **open alerts**, oldest first, two short lines each (the patient, who opens them, and **Acknowledge**; then the escalation countdown and the reason), so they show without scrolling on a laptop. Under them, the **ward summary** written by fixed rules (no AI) and **quick actions** (open the most urgent patient's record, alert history, export CSV, alert limits). A new alert also **pops up** and makes the browser tab blink, without changing the patient you are looking at. |
| **Patient List** | Every patient as one card, most urgent first, like a small bedside monitor: the score in the corner, the heart rate over the last hour, the five vitals; the frame says what to do (**solid red act now**, **dashed amber watch**, **plain stable**). Clicking a card selects that patient on the Ward Overview. The sidebar also leads to **Alerts**, **Records** (vitals history and alert log, with the CSV export) and a **Settings** pop-up, and shows whether the live feed is connected. A **How it works** pop-up explains it all in four short ideas. Panels and cards are frosted glass, and only one pop-up shows at a time. |
| **Patient** | The latest reading as a coloured strip that updates live every 5 seconds, how sure the model is, trend charts drawn on the same coloured bands (redrawn every minute), alerts, sensor problems handled, and alert limits for this patient only. |
| **Alerts** | Every alert with its readings and reasons, counted as open, escalated or acknowledged, with filters and an Acknowledge button. |
| **Notifications** | The bell shows how many of my alerts nobody has acknowledged yet; each one links to the patient. |
| **Audit log** | Admin only: who looked at or changed what. |

## Technologies
| Part | Technology |
|---|---|
| Language | Python 3.12 in Docker (the tests were last run with Python 3.13) |
| API and dashboard | Flask 3, served by gunicorn in Docker; login tokens with PyJWT; passwords hashed with Werkzeug |
| Machine learning | scikit-learn (`HistGradientBoostingClassifier`; logistic regression and random forest compared), pandas, NumPy, joblib |
| Charts | matplotlib, drawn on the server |
| Database | SQLite |
| Deployment | Docker and Docker Compose: three containers (API, dashboard, simulated phones) |
| Testing and evidence | pytest; Playwright for the screenshots (optional); Jupyter notebooks for the model work |

## How to run it

You need Docker Desktop, or Python with the packages in `requirements.txt` (the Docker image uses Python 3.12; the tests were last run with Python 3.13).

**1. Settings (once).** Copy `.env.example` to `.env` and change every value. Make each key with `python -c "import secrets; print(secrets.token_hex(32))"`. The API, the dashboard and the seed refuse to start while a value still says `change-me`. Git ignores `.env`, so the keys never reach GitHub.

**2a. With Docker (easiest).** Start Docker Desktop, then:
```bash
docker compose up --build
```
The first build takes a few minutes. Open http://localhost:8000. Stop with `Ctrl+C`.

**2b. Without Docker.** Install the packages, create the demo users once, then start each part in its own terminal:
```bash
python -m pip install -r requirements.txt
python -m app.seed                               # once: demo users and patients
python -m app.api                                # terminal 1: API on port 5000
python -m dashboard.app                          # terminal 2: dashboard on port 8000
python -m simulator.run --patients 6 --live      # terminal 3: readings for the 6 demo patients (the first minute replays 2 hours of history, then 1 hour live; Docker runs it live for 12 hours)
```

**Log in** with `dr_khan` or `dr_obi` (clinicians) or `admin`, using the `DEMO_PASSWORD` from `.env`.

**3. Run the tests.** `python -m pytest -q` (see [Testing](#testing)).

**4. Rebuild the evidence.**
```bash
python -m tools.train                    # retrain the model (validation-only choice, ADR 2 and 4), about a minute
python -m tools.independent_evaluation   # the frozen system on the 120 new patients, about 10 seconds
python -m tools.scorecard                # model scorecard, about a minute
python -m tools.try_the_doors            # security check: 40 doors, a few seconds
python -m tools.carbon                   # carbon estimate per patient-day, about 30 seconds
python -m tools.screenshots              # screenshots 01 to 07 of the running system (needs: pip install playwright)
python -m tools.demo critical            # live demo: P005 deteriorates and raises an alert, on cue
python -m tools.demo dropout             # live demo: P006's SpO2 sensor goes silent, no false alert
```

## Architecture
![Architecture](docs/architecture.png)

| Part | Folder | What it does |
|---|---|---|
| Simulated sensors and phone (edge) | [`simulator/`](simulator/) | Makes realistic readings with built-in problems (dropouts, glitches, frozen sensors, late and repeated messages). The phone buffers readings while the network is down and sends them oldest first |
| API | [`app/`](app/) | Receives readings, cleans them, runs the model, applies the alert rule, stores everything, and controls who can see what. Every endpoint is listed in [`app/README.md`](app/README.md) |
| Dashboard | [`dashboard/`](dashboard/) | The web pages clinicians and admins use: a live **Ward Overview** with one selected patient at a time, a **Patient List**, alerts, notifications, each patient's trends, and the audit log |
| Shared code | [`src/svitals/`](src/svitals/) | Risk groups, cleaning, features, labels, alert rule, model training |
| Training and evaluation tools | [`tools/`](tools/) | Retraining the model, the independent evaluation, the model scorecard (results by patient group and when a sensor stops working), the security door check, the carbon estimate, the screenshots and the live demo |
| Containers | [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) | API, dashboard and simulator each run in their own container |

The reasons for the main choices are recorded as decision records in [`docs/adr/`](docs/adr/): the first model (ADR 1), the final model and its threshold (ADR 2), the alert rule and edge buffer (ADR 3), and training the model on long sensor dropouts (ADR 4).

## Repository structure
| Folder or file | Purpose |
|---|---|
| [`app/`](app/) | Flask API: receives and cleans readings, runs the model, applies the alert rule, controls access and stores data in SQLite; also the database seed script |
| [`dashboard/`](dashboard/) | Flask web dashboard for clinicians and admins: templates, styles, fonts and page logic |
| [`simulator/`](simulator/) | Simulated sensors and patient phones, including faults, network outages and the edge buffer |
| [`src/svitals/`](src/svitals/) | Shared library used by the API, tools and notebooks: risk groups, cleaning, features, NEWS2-inspired labels, alert rule and model training |
| [`models/`](models/) | The trained gradient boosting model (`model.joblib`) and its settings (`model.json`) |
| [`data/`](data/) | Simulated patients and readings (training and demo data) and the data card |
| [`notebooks/`](notebooks/) | Jupyter notebooks: first model, model comparison, and alert policy with the network-outage test |
| [`tools/`](tools/) | Command-line tools: retraining, independent evaluation, scorecard, security check, carbon estimate, screenshots and the live demo |
| [`tests/`](tests/) | 79 automated pytest tests for the API, dashboard, model, simulator, alerts and deployment |
| [`docs/`](docs/) | Architecture diagram, decision records (ADRs), model card, results, screenshots, test plan, requirements checklist, ethics and security checklist, progress log and report material |
| `Dockerfile`, `docker-compose.yml` | Container image and the three-service setup (API, dashboard, simulator) |
| `requirements.txt`, `requirements-app.txt` | Pinned dependencies for development and for the Docker image |
| `.env.example` | Template for the private `.env` file (secret keys and demo password); `.env` itself is never committed |

## Database
SQLite, one file: `data/smartvitals.db` (in Docker, the `vitals-data` volume). Git ignores it. `python -m app.seed` creates it with 9 tables:

| Table | Holds |
|---|---|
| `users` | Staff and patient accounts, with salted password hashes and a role (clinician, admin or patient) |
| `patients` | The 6 demo patients: risk group, diabetes, conditions, age and their clinician |
| `readings` | Every reading with its status, the model's probability of Critical and any sensor flags |
| `alerts` | One alert per episode: the vitals, the reasons, who acknowledged it and when, and escalation |
| `patient_state` | Each patient's alert episode (Critical readings in a row) and when they were last seen |
| `thresholds` | Alert limits set for one patient only |
| `notifications` | What each clinician has been told |
| `audit_log` | Who looked at or changed what |
| `login_attempts` | Failed logins, for the 5-minute lock-out |

Every query passes values as parameters. Delete the file and seed again to start fresh. An admin can delete old readings and acknowledged alerts (`POST /admin/purge`, UK GDPR storage limitation); open alerts and the audit log are kept.

## Model and results
The aim is to miss as few Critical readings as possible, so the main measure is **recall for Critical** (my target: at least 0.90).

**How the model was chosen.** On the 120 learning patients only: each candidate's threshold and its validation scores come from out-of-fold predictions of those patients. Random forest (0.45 false alarms per 100 Normal readings) and gradient boosting (0.48) both reached the target; a difference under 0.1 counts as a tie, and the tie goes to the smaller file, so **gradient boosting** (444 KB against 5,486 KB, as compared) was chosen. The deployed file, `models/model.joblib`, is also trained on the sensor-dropout copies (ADR 4), so it is a little larger: 474,063 bytes (463 KB); both sizes are measured the same way (joblib, compression level 3). This corrects an earlier version that chose by the test patients' results; the tie rule was set on 3 December 2026, after seeing the validation numbers ([ADR 2](docs/adr/0002-model-and-threshold.md)).

**Independent result.** 120 new simulated patients (71,069 readings, 2,826 truly Critical), generated after every decision was frozen. The independent evaluation was run once, on 3 December 2026 ([`docs/results/independent_evaluation.md`](docs/results/independent_evaluation.md)):

| Measure | Model alone | Final system (model + safety floor) |
|---|---|---|
| Recall for Critical | 0.952 | **0.973** |
| Critical readings missed (of 2,826) | 137 | **76** |
| Precision for Critical | 0.638 | 0.637 |
| False alarms per 100 Normal readings | 0.34 | 0.34 |
| Accuracy | 0.948 | 0.948 |
| F1 (macro) | 0.816 | 0.818 |

- The **safety floor** is the points rule on the measured values: the model can make a reading more serious than the rule, never less.
- With the **alert rule**, 104 of 108 Critical episodes raised an alert, with **49 false alerts in 1,200 patient-hours** (about 4 per 100 patient-hours).
- Recall is lower for **patients with diabetes** (0.940, 49 patients) than without (0.991). This is a known weak spot.
- **Precision for Critical is 0.637**: about a third of Critical calls are not truly Critical, most of them Warning readings.
- These patients come from the same simulator, so this is independent of every development decision, but not of the simulator. It says nothing about real patients.

**Later verification runs.** On 6 December 2026 the same frozen model was re-run through the same evaluation tool as a check, and it reproduced the saved figures above exactly. These re-runs only confirm the original result: no model, threshold or alert rule was changed after the independent evaluation.

**Development results.** The 30 held-out patients (17,696 readings) were never trained on, but their results were looked at while choosing the model, the alert rule, the safety floor and dropout training, so they are not an independent test. On them: recall 0.972 for the model alone (33 missed of 1,173) and 0.981 with the safety floor; 40 of 41 episodes alerted with 5 false alerts in 300 patient-hours. When one sensor stops working for hours, recall stays at 0.905 or more on these patients, because the model also learned from long sensor dropouts (ADR 4).

**Model card** (what the model is for, how well it works, for whom, and its weak spots): [`docs/model-card.md`](docs/model-card.md). Full scorecard: [`docs/results/scorecard.md`](docs/results/scorecard.md). How the model was chosen against logistic regression and random forest: [`docs/results/model_comparison.md`](docs/results/model_comparison.md).

![Confusion matrix of the final system on the 120 new patients](docs/results/confusion_matrix_independent.png)

## Testing
```bash
python -m pytest -q
```
79 automated tests in `tests/`: **79 passed** on 3 December 2026 (screenshot 08), and again in the verification runs on 6 and 9 December 2026 (Python 3.13, scikit-learn 1.9.1; exact versions in `requirements.txt`).

| What they check | File | Tests |
|---|---|---|
| API: alerts, access control, history, sensor problems, late and repeated messages, passwords, purge, safe headers | `test_api.py` | 26 |
| Cleaning, window features (past readings only) and the alert rule | `test_cleaning_features_alerts.py` | 13 |
| Live monitor and Ward Overview: own patients only, the selected patient, alerts and acknowledgement | `test_live_monitor.py` | 11 |
| Model, validation-only choice, simulator and edge buffer | `test_model_and_simulator.py` | 10 |
| Dashboard pages, sign-in and form tokens | `test_dashboard.py` | 6 |
| Risk groups and NEWS2-inspired labels | `test_labels_and_risk.py` | 6 |
| Containers, secrets kept out of the repository, no real patient data | `test_deploy.py` | 3 |
| Training on long sensor dropouts | `test_sensor_dropouts.py` | 3 |
| The live demo tool | `test_demo_tool.py` | 1 |

Beyond these: `python -m tools.try_the_doors` (40 access checks against a throw-away copy of the system), `python -m tools.independent_evaluation` and `python -m tools.scorecard`. Each test case, its requirement, its result and its screenshot are in [`docs/test-plan.md`](docs/test-plan.md).

## Screenshots
The evidence for the test plan is in [`docs/screenshots/`](docs/screenshots/): 01 to 07 the running dashboard (made by `python -m tools.screenshots`), 08 the tests passing, 09 the independent results, 10 Docker running, 11 the door check. What each one shows, and which requirement it supports: [`docs/screenshots/README.md`](docs/screenshots/README.md).

## How the requirements are met
[`docs/requirements-checklist.md`](docs/requirements-checklist.md) lists each requirement (R1 to R11), where it is built, and the test that proves it. [`docs/test-plan.md`](docs/test-plan.md) gives the result and screenshot for each test case. Screenshots are in [`docs/screenshots/`](docs/screenshots/).

## Data
All data is generated by the project's simulator (`simulator/`); **no real patient data is used anywhere**. How readings and labels are made: [`data/DATA_CARD.md`](data/DATA_CARD.md).

## Assumptions and limitations
- The labels come from a NEWS2-inspired points rule (not official or clinically validated NEWS2), not from clinicians, so the model learns my rule, not real outcomes.
- The alert bands and the safety floor follow that NEWS2-inspired rule for teaching. They are not clinically approved thresholds, and nothing here has been clinically validated.
- All readings are simulated; results on simulated patients say nothing about real patients or real sensors.
- The simulated SpO2 has no skin-tone effect, so this prototype cannot show the known bias of pulse oximeters.
- Patients need a phone with a signal; patients without one would be left out.
- The prototype uses HTTP inside Docker; a real system would use HTTPS everywhere.
- All phones share one device key; a real system needs one key per device.
- A login token stays valid until it expires (60 minutes): logging out ends the dashboard session, but a copied token would still work until then.
- Five wrong passwords lock a username for 5 minutes, so someone who knows a username could keep that account locked.
- Escalation is checked whenever a reading arrives or a page asks for alerts; there is no separate timer, so if every phone and page went quiet an overdue alert would wait.
- Times are stored and shown in UTC.
- The carbon estimate (about 1.6 g CO2e per patient-day for 500 patients) uses illustrative server values; the model itself is about 1% of the energy ([`docs/results/carbon.md`](docs/results/carbon.md)).

Full list: [`docs/assumptions.md`](docs/assumptions.md).

## Use of AI tools
Claude (Anthropic) was used as an AI assistant during the development of this project to provide support with the work.

## References
Harvard style: [`docs/report/references.md`](docs/report/references.md).

## Credits
The dashboard uses the **Inter** typeface by The Inter Project Authors, bundled in [`dashboard/static/fonts`](dashboard/static/fonts) under the SIL Open Font License 1.1 (licence text in `OFL.txt` there).
