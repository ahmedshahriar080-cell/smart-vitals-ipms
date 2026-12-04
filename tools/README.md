# tools/: evaluation tools

Run from the project folder.

| Tool | Command | What it writes |
|---|---|---|
| Retrain the model | `python -m tools.train` | `models/model.joblib`, `models/model.json`, `docs/results/metrics.json`: compares the models on the 120 learning patients (validation only), applies the tie rule (ADR 2) and trains the chosen one with the sensor-dropout copies (ADR 4) |
| Model scorecard | `python -m tools.scorecard` | `docs/results/scorecard.md`, `dropout_before_after.png`, `confusion_matrix.png`: the final model's scores on the 30 development patients, results by patient group, on 60 other patients, and when one sensor stops working (ADR 4). The independent result is made by `tools.independent_evaluation` |
| Independent evaluation | `python -m tools.independent_evaluation` | `docs/results/independent_evaluation.md`, `.json`, `confusion_matrix_independent.png`: the frozen final system (model, threshold, safety floor, alert rule) on 120 new patients (seed 20261203), run once. `--figure-only` redraws the chart from the saved results |
| Carbon estimate | `python -m tools.carbon` | `docs/results/carbon.md`, `carbon.png`: grams of CO2e per patient-day (SCI, ISO/IEC 21031:2024), using the model's measured speed and illustrative server values |
| Try the doors | `python -m tools.try_the_doors` | `docs/results/try_the_doors.md`: 34 attempts to get in as the wrong person (no key, forged or expired tokens, another clinician's patient, the patient role, the admin pages, the live monitor, the live patient page, notifications, no form token) and 6 that should get in. Uses a throw-away copy of the system |
| Screenshots | `python -m tools.screenshots` | `docs/screenshots/01_ward_board.png` to `07_sensor_problems.png`: opens the **running** system in Edge or Chrome, logs in as the right person for each one and saves it (it also saves SpO2 limits for P004 as dr_khan, for screenshots 05 and 06). Needs `pip install playwright` once; the password comes from `.env` |
| Live demo | `python -m tools.demo critical [P005]` and `python -m tools.demo dropout [P006]` | Makes the demo's two moments happen on cue, through the real API with the device key from `.env`: a patient gets 3 Critical readings (an alert, a pop-up on the Ward Overview), or one reading arrives with the SpO2 sensor silent (no false alert). Nothing is changed by hand in the database |
