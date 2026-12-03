# app/: the API (R4, R5, R6, R7, R9, R10, R11)

A Flask API, the centre of the system. Start it with `python -m app.api` (port 5000), or with Docker.

| File | What it does |
|---|---|
| `api.py` | The endpoints below. Each reading is cleaned, scored by the model (never below the points rule), checked against the patient's own limits and the alert rule, and stored |
| `security.py` | Salted password hashes, login tokens (JWT, 60 minutes), the device key check, who may see which patient, and the check that refuses the example keys |
| `db.py` | The SQLite tables: users, patients, readings, alerts, alert state, limits, notifications, audit log, login attempts |
| `seed.py` | Creates the database, the demo users and the 6 demo patients: `python -m app.seed` |

## Endpoints

Every endpoint except `/health`, `/ingest` and `/auth/login` needs the header `Authorization: Bearer <token>` from `/auth/login`.
Answers are JSON. Errors are `{"error": "..."}` with 400 (bad input), 401 (not logged in, or a bad device key), 403 (your
role or this patient is not allowed), 404 (no such patient or alert) or 429 (locked after 5 failed logins).

| Method and path | Who | What it does |
|---|---|---|
| `GET /health` | anyone | `{"ok": true, "model": ...}`: used by Docker to know the API is up |
| `POST /ingest` | a phone (header `X-Device-Key`) | One reading: `message_id`, `patient_id`, `measured_at` (ISO 8601) and the vitals. A repeated `message_id` is ignored. A reading measured more than 5 minutes in the future is refused (check the device's clock) |
| `POST /auth/login` | anyone | `{"username", "password"}` → `{"token", "role", "name"}` |
| `GET /patients` | all roles | The patients you may see, with their last status, whether the sensor is offline and how many alerts are open |
| `GET /monitor` | clinician, admin | The live board's data: each of your patients' latest vitals, recent heart rate and open alerts. `?minutes=5..120`, `?patient=P001` for one patient |
| `GET /patients/<id>/readings` | all roles (your patients) | Readings in time order. `?hours=` (more than 0, at most 72), `?until=` (ISO time), `?status=Normal\|Warning\|Critical`, `?newest=N` (newest first, at most 500) |
| `GET /patients/<id>/alerts` | all roles (your patients) | Every alert for the patient, oldest first, with its reasons |
| `GET /alerts` | clinician, admin | Your patients' alerts, newest first (an admin sees all) |
| `POST /alerts/<id>/ack` | clinician, admin | Acknowledge an alert. A second acknowledgement keeps the first person and time |
| `GET /patients/<id>/thresholds` | clinician, admin | The patient's own alert limits |
| `PUT /patients/<id>/thresholds` | clinician, admin | `{"spo2": {"crit_low": 90, "warn_low": 93}}`: each limit within what a sensor can report, in the order crit_low < warn_low < warn_high < crit_high |
| `GET /notifications` | clinician, admin | The alerts and escalations sent to you, and how many alerts you may see are still open |
| `GET /admin/audit` | admin | The newest 200 audit log entries |
| `POST /admin/purge` | admin | `{"days": 30}`: deletes readings, acknowledged alerts, notifications and failed-login records older than that. Alerts nobody has acknowledged, and their readings, are kept. The audit log is kept |

**Access rules:** a clinician sees only their own patients; the patient role sees only their own readings and alerts; the
admin sees everything, including the audit log. Five failed logins lock that username for 5 minutes. Every login, patient
view, change of limits, export and refused attempt is written to the audit log.

**Escalation:** an alert nobody acknowledges within 5 minutes is escalated once to the admins. This is checked whenever a
reading arrives and whenever a page asks for the alerts, so no page has to be open.

**Keys:** the API refuses to start while `SECRET_KEY` or `DEVICE_KEY` is missing or still the `change-me` example from
`.env.example`, and the seed refuses the example `DEMO_PASSWORD`.
