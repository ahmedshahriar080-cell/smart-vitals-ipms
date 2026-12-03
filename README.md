# Smart Vitals: Intelligent Patient Monitoring System

> A prototype for MedLink Community Health Trust that streams simulated vital signs from patients at home, classifies each reading as Normal, Warning or Critical with a machine-learning model, alerts the patient's clinician, and shows trends on a secure dashboard.

**Student:** Joy · **Module:** CMS22301 Intelligent Systems and Emerging Technologies · Ravensbourne University London · 2026

![The Ward Overview: the patient selector, one selected patient with vitals, score and trend chart, and the open alerts](docs/screenshots/01_ward_board.png)

## What it does
Each patient wears sensors for heart rate, blood oxygen (SpO2), blood pressure, temperature and, for patients with diabetes, glucose. Their phone sends one reading a minute to the system. The model labels every reading; when a patient has two Critical readings in a row (or one the model is at least 90% sure of), their clinician gets **one alert per episode**, with the patient ID, the vital signs and the time. An alert nobody acknowledges within 5 minutes is escalated to the admins.

Clinicians see only their own patients: a security check tries 34 ways in as the wrong person, and all 34 are refused; 22 refused attempts are written to the audit log ([`docs/results/try_the_doors.md`](docs/results/try_the_doors.md)). The system is a prototype for teaching, uses only simulated data, and is not a medical device: the clinician decides.

## The dashboard: an observation chart
The design is modelled on the paper **NEWS2 observation chart** used in UK hospitals: each vital sign is coloured by its points in the same NEWS2-style rule that labelled the training data (plain 0, light amber 1, amber 2, red 3). So the screen shows *why* a patient is flagged, not only *that* they are.

The demo ward has **6 patients**, never more: dr_khan looks after 5, dr_obi looks after P002 (so the access-control demo still works), and the admin sees all 6. The design is calm: three colours only, and amber or red appear only where something is wrong. The full design specification (colours with measured contrast, components, accessibility, breakpoints) is in [`docs/design-system.md`](docs/design-system.md).

The look is charcoal glass: a near-black page (like a hospital monitor) with frosted, slightly see-through panels, and only three colours, each with one meaning: **blue** for everything that is not an alarm, **amber** for watch and **red** for act now. On a quiet ward the screen is all blue, so anything amber or red needs a look. Teal and light warm-stone versions are one file each in `docs/themes/`. Critical is never shown by colour alone: it always comes with its word, its score and its alert. Status colours (blue Normal, amber Warning, red Critical) and NEWS2 point colours (amber for 1 and 2, red for 3) always mean the same thing. All of the dashboard's colours are in one file, [`dashboard/templates/_theme.html`](dashboard/templates/_theme.html).

| Page | What it shows, in one sentence |
|---|---|
| **Ward Overview** | One screen, updated every 5 seconds without reloading, that answers *who needs me now?* without clutter. Four summary cards (patients, open alerts, warning, critical); a **patient selector** with every patient's ID and a status dot (red: act now, amber: watch, blue: stable, grey: sensor offline); and **one selected patient** at a time: the model's decision, alerts waiting, age, conditions and risk, the NEWS2-style **score** in a ring (dashed when a vital is missing, so the real score may be higher), the five vitals with their change since about an hour ago (a vital is tinted only when it scores points), and one vital's **trend chart** with tabs (heart rate, blood pressure, SpO2, temperature, and glucose where it is monitored) and 1, 6 or 12 hours, in UTC. Clicking another ID changes all of it at once, from that patient's own data; the choice stays in the address, so a refresh keeps it. On the right, at the top, the **open alerts**, oldest first, two short lines each (the patient, who opens them, and **Acknowledge**; then the escalation countdown and the reason), so they show without scrolling on a laptop. Under them, the **ward summary** written by fixed rules (no AI) and **quick actions** (open the most urgent patient's record, alert history, export CSV, alert limits). A new alert also **pops up** and makes the browser tab blink, without changing the patient you are looking at. |
| **Patient List** | Every patient as one card, most urgent first, like a small bedside monitor: the score in the corner, the heart rate over the last hour, the five vitals; the frame says what to do (**solid red act now**, **dashed amber watch**, **plain stable**). Clicking a card selects that patient on the Ward Overview. The sidebar also leads to **Alerts**, **Records** (vitals history and alert log, with the CSV export) and a **Settings** pop-up, and shows whether the live feed is connected. A **How it works** pop-up explains it all in four short ideas. Panels and cards are frosted glass, and only one pop-up shows at a time. |
| **Patient** | The latest reading as a coloured strip that updates live every 5 seconds, how sure the model is, trend charts drawn on the same coloured bands (redrawn every minute), alerts, sensor problems handled, and alert limits for this patient only. |
| **Alerts** | Every alert with its readings and reasons, counted as open, escalated or acknowledged, with filters and an Acknowledge button. |
| **Notifications** | The bell shows how many of my alerts nobody has acknowledged yet; each one links to the patient. |
| **Audit log** | Admin only: who looked at or changed what. |

## Architecture
![Architecture](docs/architecture.png)

| Part | Folder | What it does |
|---|---|---|
| Simulated sensors and phone (edge) | [`simulator/`](simulator/) | Makes realistic readings with built-in problems (dropouts, glitches, frozen sensors, late and repeated messages). The phone buffers readings while the network is down and sends them oldest first |
| API | [`app/`](app/) | Receives readings, cleans them, runs the model, applies the alert rule, stores everything, and controls who can see what. Every endpoint is listed in [`app/README.md`](app/README.md) |
| Dashboard | [`dashboard/`](dashboard/) | The web pages clinicians and admins use: a live **Ward Overview** with one selected patient at a time, a **Patient List**, alerts, notifications, each patient's trends, and the audit log |
| Shared code | [`src/svitals/`](src/svitals/) | Risk groups, cleaning, features, labels, alert rule, model training |
| Evaluation tools | [`tools/`](tools/) | The model scorecard (results by patient group and when a sensor stops working), the security door check and the carbon estimate |
| Containers | [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) | API, dashboard and simulator each run in their own container |

The reasons for the main choices are recorded as decision records in [`docs/adr/`](docs/adr/): the first model (ADR 1), the final model and its threshold (ADR 2), the alert rule and edge buffer (ADR 3), and training the model on long sensor dropouts (ADR 4).

## Model and results
The aim is to miss as few Critical readings as possible, so the main measure is **recall for Critical** (my target: at least 0.90).

**How the model was chosen.** On the 120 learning patients only: each candidate's threshold and its validation scores come from out-of-fold predictions of those patients. Random forest (0.45 false alarms per 100 Normal readings) and gradient boosting (0.48) both reached the target; a difference under 0.1 counts as a tie, and the tie goes to the smaller file, so **gradient boosting** (444 KB against 5,486 KB) was chosen. This corrects an earlier version that chose by the test patients' results; the tie rule was set on 3 December 2026, after seeing the validation numbers ([ADR 2](docs/adr/0002-model-and-threshold.md)).

**Independent result.** 120 new simulated patients (71,069 readings, 2,826 truly Critical), made after every decision was frozen and run once ([`docs/results/independent_evaluation.md`](docs/results/independent_evaluation.md)):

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

**Development results.** The 30 held-out patients (17,696 readings) were never trained on, but their results were looked at while choosing the model, the alert rule, the safety floor and dropout training, so they are not an independent test. On them: recall 0.972 for the model alone (33 missed of 1,173) and 0.981 with the safety floor; 40 of 41 episodes alerted with 5 false alerts in 300 patient-hours. When one sensor stops working for hours, recall stays at 0.905 or more on these patients, because the model also learned from long sensor dropouts (ADR 4).

**Model card** (what the model is for, how well it works, for whom, and its weak spots): [`docs/model-card.md`](docs/model-card.md). Full scorecard: [`docs/results/scorecard.md`](docs/results/scorecard.md). How the model was chosen against logistic regression and random forest: [`docs/results/model_comparison.md`](docs/results/model_comparison.md).

![Confusion matrix of the final system on the 120 new patients](docs/results/confusion_matrix_independent.png)

## How the requirements are met
[`docs/requirements-checklist.md`](docs/requirements-checklist.md) lists each requirement (R1 to R11), where it is built, and the test that proves it. [`docs/test-plan.md`](docs/test-plan.md) gives the result and screenshot for each test case. Screenshots are in [`docs/screenshots/`](docs/screenshots/).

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

**Database.** SQLite, one file: `data/smartvitals.db` (in Docker, the `vitals-data` volume). `python -m app.seed` creates the tables, the 3 staff accounts, one patient account and the 6 demo patients; delete the file and seed again to start fresh. Git ignores it.

**3. Run the tests.**
```bash
python -m pytest
```
79 automatic tests check every requirement, including bad data, dead sensors, a device clock running ahead, access control, the live monitor, the data purge and the container set-up.

**4. Rebuild the evidence.**
```bash
python -m tools.scorecard        # model scorecard, about a minute
python -m tools.try_the_doors     # security check: 40 doors, a few seconds
python -m tools.carbon            # carbon estimate per patient-day, about 30 seconds
python -m tools.screenshots       # screenshots 01 to 07 of the running system (needs: pip install playwright)
python -m tools.demo critical     # live demo: P005 deteriorates and raises an alert, on cue
python -m tools.demo dropout      # live demo: P006's SpO2 sensor goes silent, no false alert
```

## Data
All data is simulated by my own code; **no real patient data is used anywhere**. How readings and labels are made: [`data/DATA_CARD.md`](data/DATA_CARD.md).

## Assumptions and limitations
- The labels come from a points rule modelled on NEWS2, not from clinicians, so the model learns my rule, not real outcomes.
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
I used Claude (Anthropic's AI assistant) during this project, and I declare it here as the university requires.
- **Code:** Claude wrote most of the code and automatic tests with me, step by step, and explained each part. This includes the model scorecard, which found the sensor-dropout weakness, the fix in ADR 4, the security door check and the carbon estimate. I ran everything on my own computer, reported problems, and checked the results.
- **Design:** Claude produced the dashboard design (the observation-chart idea, colours and layout) and the design specification at my request.
- **Documentation:** Claude filled in the requirements checklist, the test plan, the approaches comparison (`docs/approaches.md`), the model card and this README from my project's results, and drew the architecture diagram. I checked them against my own screenshots.
- **Presentation:** Claude built the slides and speaker notes from the project's results at my request; I present them myself.
- **My own work:** I set up and ran the system, Docker and GitHub on my computer, ran the tests, and chose the design direction (three colours, one patient at a time on the Ward Overview after a reference design, five patients per clinician). Screenshots 01 to 07 are made by the project's screenshot tool (`python -m tools.screenshots`); Claude ran it again on 3 December 2026 after the alert-lines change. Screenshots 08, 09 and 11 were made by Claude the same day from real runs of this code in its own workspace (the tests, the saved independent results and the door check).
- **Model-selection correction and independent evaluation:** after a reviewer found that the model had been chosen using the test patients, Claude corrected the selection code (validation only), ran notebook 02 again and ran the independent evaluation on 120 new patients. I chose the tie rule that keeps gradient boosting (ADR 2).
- **Backup demo video:** Claude recorded a 2-minute backup demo of the running system automatically, with captions, for use if the live demo fails.
- **Audit:** at the end, at my request, Claude audited the whole project (code, health logic, security and documentation), fixed the problems it found and added a test for each; they are listed in `docs/progress-log.md`.
- **Report:** I wrote the technical report myself. Claude explained concepts, gave feedback, suggested edits that I accepted or rejected, and, at my request, added the set-book references and citations, corrected a few sentences after the dashboard and the model evaluation changed, and shortened repeated sentences to fit the word limit.

## References
Harvard style: [`docs/report/references.md`](docs/report/references.md).

## Credits
The dashboard uses the **Inter** typeface by The Inter Project Authors, bundled in [`dashboard/static/fonts`](dashboard/static/fonts) under the SIL Open Font License 1.1 (licence text in `OFL.txt` there).
