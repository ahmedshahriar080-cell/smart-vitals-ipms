# dashboard/: the clinician dashboard (R5, R8, R10)

A Flask web app that talks to the API. Start it with `python -m dashboard.app` (port 8000), or with Docker.

| Page | What it shows |
|---|---|
| Sign in | Username and password; the API checks them and returns a login token |
| Patients | A summary of Critical, Warning, Normal and offline patients, then the list, most urgent first, with risk group, conditions, status, last reading and open alerts |
| Patient | Latest vital signs, the model's confidence, trend charts (1, 6 or 12 hours), the patient's alerts, the sensor problems handled, and alert limits for this patient only |
| Alerts | All alerts for my patients, with the readings and reasons; acknowledge button |
| Audit log | Admin only: who looked at or changed what |

`app.py` holds the routes and draws the trend charts with matplotlib; `templates/` holds the pages. Every form carries a token against cross-site request forgery.
