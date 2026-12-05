# Screenshots: the evidence

Screenshots 01 to 07 are taken by `python -m tools.screenshots` while the system runs (`docker compose up --build`).
08 and 11 are the terminal output of `python -m pytest -v` and `python -m tools.try_the_doors`, run on 3 December 2026 with the system running; 09 is a picture of the saved results file `docs/results/independent_evaluation.md`; 10 was taken on my own computer with Docker on 5 December 2026, running the final version.

| No. | File | What it shows | Evidence for |
|---|---|---|---|
| 01 | `01_ward_board.png` | The Ward Overview as dr_khan: summary cards, the patient selector with a dot per patient, one selected patient (status, score, five vitals with their change, a trend chart); on the right the open alerts (two lines each, with Acknowledge), the ward summary and quick actions | R1, R2, R4; T1 |
| 02 | `02_patient_trends.png` | The trend charts of a patient with an open alert | R6, R8; T5, T6 |
| 03 | `03_alerts.png` | The Alerts page: open, escalated and acknowledged alerts with the vitals and the reasons | R4; T3 |
| 04 | `04_access_refused.png` | dr_khan opening dr_obi's patient P002: refused (403) | R5; T4 |
| 05 | `05_limits_saved_P004.png` | The SpO2 alert limits dr_khan saved for P004 only (the change is in the audit log, 06) | R10; T11 |
| 06 | `06_audit_log.png` | The audit log as admin, with the `set:thresholds` change for P004 | R5, R10; T11 |
| 07 | `07_sensor_problems.png` | Missing, late, out-of-order or impossible values the system caught, and the status it gave | R9; T7, T8, T9 |
| 08 | `08_tests_passed.png` | `python -m pytest`: all tests pass | all; test plan |
| 09 | `09_model_results.png` | The independent evaluation (`docs/results/independent_evaluation.md`): the final system on 120 new patients, run once, beside the 30 development patients, with the confusion matrix and the results by patient group | R3; T2 |
| 10 | `10_docker_running.png` | `docker compose up --build -d`, then `docker compose ps`: the three containers of the final version running, the api healthy. Taken on my own computer with Docker on 5 December 2026 (a first Docker run was on 3 December) | R11; T12 |
| 11 | `11_door_check.png` | `python -m tools.try_the_doors`: 40 of 40 doors behave | R5; T4 |
