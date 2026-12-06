# Ethics, security, privacy, sustainability and society (Output 3, LO3)

Who Smart Vitals could harm or leave out, and what the design does about it. Every row points to evidence: a test, a number or a screenshot. This is the evidence for the report's ethics section; the discussion in the report is my own.

## The five lenses

| Lens | Biggest risk | Evidence | What I changed | What is left |
|---|---|---|---|---|
| **Ethical** | The model works less well for some patients, and clinicians may trust a quiet screen too much (automation bias: Goddard, Roudsari and Wyatt, 2012) | On the 120 new simulated patients (independent evaluation, with the safety floor), recall for Critical was 0.940 for patients with diabetes against 0.991 without (49 and 71 patients); on the 30 development patients the model alone gave 0.912 against 0.994; no skin-tone effect is simulated, although real pulse oximeters over-estimate oxygen in people with darker skin (DHSC, 2024) | Recall reported by group in the [model card](model-card.md); the dashboard shows why a reading is Critical, how sure the model is, and the raw trends; the clinician decides; training on sensor dropouts raised recall for diabetes on the development patients from 0.893 to 0.912 (ADR 4) | Small groups; labels come from my own rule and were never checked by clinicians; the oximeter bias cannot be tested on simulated data |
| **Security** | Someone sees or changes another clinician's patients, or sends fake readings | The door check refuses all 34 wrong-person attempts and writes 22 of the refusals to the audit log ([`try_the_doors.md`](results/try_the_doors.md), screenshot 11); 79 automatic tests pass | Login tokens that expire, roles, lockout after 5 failed logins, salted password hashes, form tokens against cross-site request forgery, keys in `.env` kept off GitHub | **One device key is shared by all phones**, so one leaked key could send fake readings for any patient: a real system needs a key per device. The prototype uses HTTP; a real one needs HTTPS |
| **Privacy** | Health data is special category data under UK GDPR; it could be exposed, or kept too long | No real patient data (`test_no_real_patient_data_...`); patients are stored by ID only, with no names, addresses or NHS numbers; every view and every CSV export is in the audit log (screenshot 06) | Data minimisation (only vitals, risk group, conditions and age); clinicians see only their own patients; the admin can delete old data (`/admin/purge`) | A real deployment needs a DPIA and a lawful basis first; the database file is not encrypted at rest |
| **Sustainability** | The always-on server, and making its hardware, cost far more carbon than the model | About 1.6 g CO2e per patient-day for 500 patients; the model is about 1% of the energy ([`carbon.md`](results/carbon.md)) | A small model (463 KB); one image for all three containers; sharing a server would cut the estimate to 0.4 g | The Alerts page reloads every 15 seconds (5,760 loads a day per open screen); the patient page redraws a 150 KB trend chart every minute; the phone sends every reading even when the patient is stable |
| **Societal** | Patients without a smartphone, good signal or digital skills are left out (2.2 million UK adults are offline: Good Things Foundation, 2026); too many alerts overload staff | During a 30-minute network outage the phone buffer lost no readings and every patient was still alerted, against 2 patients never alerted with no buffer (ADR 3); one alert per episode gave 39 alerts instead of 1,584 in 300 patient-hours | The patient does not have to do anything in an app; the phone keeps readings while the signal is down; alerts are confirmed and escalated if nobody acknowledges them | No route for patients without a smartphone (for example a home hub or a carer's phone); the patient side is not designed for different languages or disabilities |

## Checklist

### Data protection (R5, R7)
- [x] **No real patient data anywhere.** Every patient and reading is simulated by my own code ([data card](../data/DATA_CARD.md)); an automatic test checks it.
- [x] **Special category data.** A real MedLink system would need a DPIA before processing, a lawful basis (for NHS direct care usually UK GDPR Article 6(1)(e) with Article 9(2)(h)), data minimisation, storage limitation and security. Not legal advice.
- [x] **Only the data the system needs:** vitals, risk group, conditions and age, under a patient ID.
- [x] **Retention:** the admin can delete readings, alerts and notifications older than a number of days (`/admin/purge`); each purge is logged.

### Security (R5)
- [x] **Clinicians see only their own patients; the patient role sees only their own data.** Tested by T4 and the door check.
- [x] **Passwords hashed, keys in `.env`.** Salted hashes; `.env` is ignored by git and was checked on GitHub.
- [x] **Encryption explained.** The prototype uses HTTP inside Docker; a real system would put HTTPS in front of the API and dashboard and encrypt the phone's connection.
- [x] **Audit log** of logins, views, changes and refused attempts (admin only; screenshot 06).
- [x] **Attack surface.** Feed: device key, input checks, duplicates ignored. API: expiring tokens, roles, lockout. Model: impossible values are flagged, so a glitch cannot raise a Critical alert. Dashboard: form tokens, cookies not readable by scripts, pages that no other site may show in a frame (against clickjacking) and patient pages that are never cached. Keys: the system refuses to start with the example keys from `.env.example`. Login: a wrong username takes as long as a wrong password, so usernames cannot be guessed from timing.

### Safety and fairness
- [x] **Missed Critical against false alarm.** I favour catching Critical readings and control alarm fatigue with confirmed alerts, one per episode. In the live system the points rule is also a safety floor: the model can never show a reading as less serious than the rule. On 120 new patients, run once after every decision was frozen: recall for Critical 0.973 (0.952 for the model alone), 0.34 false alarms per 100 Normal readings, and 49 false alerts in 1,200 patient-hours (`results/independent_evaluation.md`). That is more false alerts per hour than the 30 development patients showed (5 in 300), so alarm fatigue remains a real risk.
- [x] **Every group.** Reported in the model card. On the 120 new simulated patients (with the safety floor): diabetes 0.940, no diabetes 0.991; Low risk 0.993, Medium 0.968, High 0.969. Patients with diabetes remain the weakest group, as on the 30 development patients (model alone: diabetes 0.912, high risk 0.943). A clinician can also set glucose limits for one patient as a safety net (R10).
- [x] **The clinician sees how sure the model is, and why.** The clinician decides; acknowledgements are logged.
- [x] **A prototype, not a medical device:** stated in the README and the model card.

### Sustainability and society
- [x] **Computing used:** see [`carbon.md`](results/carbon.md). Training takes about a minute, once when the Docker image is built or when the scikit-learn version changes.
- [x] **Who could be left out:** patients without a wearable, smartphone or signal; see the societal row above.
- [x] **AI use declared** in the README.

## If Smart Vitals were real

| Rule | What it asks | Where this project stands |
|---|---|---|
| UK GDPR | Health data is special category; a DPIA before starting | Data minimisation, access control, audit log and retention are built in; a DPIA would come first |
| MHRA, UK Medical Devices Regulations 2002 | Software with a medical purpose can be a medical device | This is a teaching prototype, **not a medical device** |
| NHS DCB0129 and DCB0160 | The maker and the NHS deployer each manage clinical risk, signed off by a clinical safety officer | A first hazard log is below |
| EU AI Act (if sold in the EU) | Medical-device AI that needs an independent check is high-risk | It would be high-risk: transparency, human oversight and logging are already started |
| ATRS (UK public sector) | Publish how an algorithmic tool is used | The [model card](model-card.md) is a first version |

## First hazard log

| Hazard | Cause | Control in this prototype | Evidence |
|---|---|---|---|
| A deteriorating patient gets no alert | Model misses a Critical reading; sensor or network failure | Low threshold and the safety floor (recall for Critical 0.973 on 120 new simulated patients; 104 of 108 Critical episodes alerted); training on sensor dropouts; phone buffer; sensor shown offline | Independent evaluation; scorecard (development); ADR 3; ADR 4; T2; T7 |
| Clinicians ignore alerts (alarm fatigue) | Too many false alerts | Confirmed alerts, one per episode; escalation after 5 minutes; the Ward Overview's open alerts show a countdown to escalation | Notebook 03: 39 alerts instead of 1,584 |
| A clinician acts on the wrong patient's data, or data leaks | Access-control fault | Roles, tokens, refusals logged | Door check: 34 of 34 refused (40 of 40 checks as expected) |
| A sensor glitch looks like an emergency | Impossible values (for example heart rate 250) | Flagged as a sensor error, never Critical | T9 |
| A patient's card freezes and their alerts stop | A phone's clock runs far ahead, so its reading stays the newest | Readings measured more than 5 minutes in the future are refused | T13 |
| An alert nobody answered disappears | The retention purge deletes old data | The purge keeps every unacknowledged alert and its reading | T14 |

## References
- DHSC (2024) *Equity in medical devices: independent review*. London: Department of Health and Social Care.
- Goddard, K., Roudsari, A. and Wyatt, J.C. (2012) 'Automation bias: a systematic review of frequency, effect mediators, and mitigators', *Journal of the American Medical Informatics Association*, 19(1), pp. 121–127.
- Good Things Foundation (2026) *Digital Nation 2026*. Sheffield: Good Things Foundation.
- Green Software Foundation (2024) *Software Carbon Intensity specification* (ISO/IEC 21031:2024).
