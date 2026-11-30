# Screenshots: the evidence

Screenshots 01 to 07 are taken by `python -m tools.screenshots` while the system runs (`docker compose up --build`).
08 and 11 are of the terminal (Windows + Shift + S); 09 and 10 were taken earlier.

| No. | File | What it shows | Evidence for |
|---|---|---|---|
| 01 | `01_ward_board.png` | The ward board as dr_khan: alert tickets, the ward pulse, patients in the Act now, Watch and Stable lanes, all 20 sensors streaming | R1, R2, R4; T1 |
| 02 | `02_patient_trends.png` | A patient with an open alert: the latest reading, trend charts, alerts and sensor problems | R6, R8; T5, T6 |
| 03 | `03_alerts.png` | The Alerts page: open, escalated and acknowledged alerts with the vitals and the reasons | R4; T3 |
| 04 | `04_access_refused.png` | dr_khan opening dr_obi's patient P002: refused (403) | R5; T4 |
| 05 | `05_limits_saved_P004.png` | dr_obi saving SpO2 alert limits for P004 only; the chart shows them as dotted and dashed lines | R10; T11 |
| 06 | `06_audit_log.png` | The audit log as admin, with the `set:thresholds` change for P004 | R5, R10; T11 |
| 07 | `07_sensor_problems.png` | Missing, late, out-of-order or impossible values the system caught, and the status it gave | R9; T7, T8, T9 |
| 08 | `08_tests_passed.png` | `python -m pytest`: all tests pass | all; test plan |
| 09 | (earlier) | The model's results on unseen patients | R3; T2 |
| 10 | (earlier) | `docker compose up`: the three containers running | R11; T12 |
| 11 | `11_door_check.png` | `python -m tools.try_the_doors`: 40 of 40 doors behave | R5; T4 |
