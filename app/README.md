# app/: the API (R4, R5, R6, R7, R9, R10, R11)

A Flask API, the centre of the system. Start it with `python -m app.api` (port 5000), or with Docker.

| File | What it does |
|---|---|
| `api.py` | The endpoints: `/ingest` (readings from phones, with the device key), `/auth/login`, `/patients`, `/alerts`, `/alerts/<id>/ack`, `/patients/<id>/thresholds`, `/admin/audit`, `/admin/purge`. Each reading is cleaned, scored by the model and checked by the alert rule |
| `security.py` | Salted password hashes, login tokens (JWT, 60 minutes) and the device key check |
| `db.py` | The SQLite tables: users, patients, readings, alerts, alert state, limits, notifications, audit log, login attempts |
| `seed.py` | Creates the demo users and patients: `python -m app.seed` |

**Access rules:** a clinician sees only their own patients; the patient role sees only their own readings; the admin sees everything, including the audit log. Five failed logins lock the account for a while. Every login, patient view and change of limits is written to the audit log.
