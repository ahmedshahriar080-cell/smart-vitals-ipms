# Data card

**No real patient data is used anywhere in this project** (brief, requirement 7). Every patient, reading and label is simulated by my own code.

| | |
|---|---|
| **Type** | Simulated by my own code (`simulator/generator.py`, seed 7). Practice file `demo_vitals.csv` comes from the starter kit and is not used for results |
| **Licence and attribution** | Not an open dataset: generated data, no licence issues. The labelling rule is modelled on NEWS2 (Royal College of Physicians, 2017) |
| **How readings are made** | One reading per patient per minute for 600 minutes (10 hours). Each vital has a patient baseline, slow AR(1) drift and a gentle daily rhythm (the *true* values). Deterioration episodes start at random, more often in higher-risk patients: respiratory, infection, hypertensive crisis, fast heart rhythm, slow heart rhythm, low glucose, high glucose. Each ramps up, holds and ramps down. The sensor then reports the true value plus measurement noise |
| **How labels are made** | A points rule on the **true** values (`src/svitals/labels.py`): heart rate, SpO2, systolic BP and temperature use the NEWS2 bands; diastolic BP and glucose (diabetic patients only) use bands I chose myself. Critical = 7 or more points, or one vital worth 3 together with 5 or more in total. Warning = 3 or more points, or any single vital worth 3. Because the model sees the noisy *measured* values and not the true ones, it cannot simply copy the rule |
| **Patients and risk groups** | 150 patients: 46 Low, 74 Medium, 30 High risk (risk from conditions, age and admissions: `src/svitals/risk.py`). 45 have diabetes |
| **Problems built in to test R9** | One vital missing in 1.5% of readings; the whole sensor quiet for 3 to 12 minutes (0.15% chance per minute); an impossible value in 0.4% of vitals (0, 250, 999, -1); a frozen sensor (12 identical readings) in 6% of patients; and, in the message feed, 2% of messages arrive 2 to 10 minutes late and 3% are sent more than once |
| **Rows and columns** | `sim_vitals.csv`: 90,000 rows, 18 columns (98.6% usable: at least 3 of the 4 core vitals present). `sim_patients.csv`: 150 rows |
| **Where it is stored** | `data/sim_vitals.csv` (training table), `data/sim_patients.csv` (patients). Rebuild with `python -m simulator.build_dataset` |

## Labels in the training table
Normal 88.2%, Warning 7.3%, Critical 4.6%. Always answering "Normal" would be right 88% of the time and never raise an alert.

## Columns of `sim_vitals.csv`
| Column | Meaning | Units | Notes |
|---|---|---|---|
| patient_id, minute | patient and minute number (0 to 599) | | not given to the model |
| risk_level | 1 Low, 2 Medium, 3 High | | model input |
| diabetic | 1 if the patient has diabetes | | model input |
| heart_rate | measured heart rate | bpm | impossible values removed; gaps are empty |
| spo2 | blood oxygen saturation | % | |
| systolic_bp, diastolic_bp | blood pressure | mmHg | |
| temperature | body temperature | °C | |
| glucose | blood glucose | mg/dL | only for patients with diabetes (empty otherwise: 71% of rows) |
| hr_mean5, spo2_min5, sbp_mean5, temp_mean5 | mean or minimum of the last 5 readings | | the "sequence" part: catches slow change |
| spo2_delta, hr_delta | change since the previous reading | | |
| usable | at least 3 of the 4 core vitals present | | unusable rows are kept out of training; the live system answers "No data" for them |
| status | Normal, Warning or Critical | | the label (from the true values) |

## Known limitations
- **Simulated patients are simpler than real ones**: seven episode types, smooth ramps, no medication, no sleep, no exercise.
- **The labels come from my own rule.** A model trained on rule-made labels learns that rule plus the sensor noise: it says nothing about whether the rule is clinically right. The rule is not NEWS2 and not a clinical score.
- **Little diversity**: no ethnicity, skin tone (which affects pulse oximeter accuracy in practice), sex or pregnancy in the simulation, so fairness could only be tested across risk groups and diabetes.
- **Ten hours per patient**, one reading a minute: no day-to-day patterns.
