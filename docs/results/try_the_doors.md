# Try the doors

**40 of 40 doors behaved as expected.** 34 of 34 doors stayed shut for the wrong person, and 6 of 6 opened for the right one. 22 refused attempts were written to the audit log.

Made by `python -m tools.try_the_doors` on a throw-away copy of the system (temporary database, made-up keys). HTTP codes: 200 OK, 302 sent to the login page, 400 bad request, 401 not logged in or bad key, 403 not allowed, 404 not found, 429 locked after too many failed logins.


## Device feed (/ingest)

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Send a reading with no device key | anyone | 401 | 401 | PASS |
| Send a reading with the wrong device key | anyone | 401 | 401 | PASS |
| Send a reading with a clinician's login token instead of the device key | dr_khan | 401 | 401 | PASS |
| Send a reading for a patient that does not exist | a real device | 404 | 404 | PASS |

## Login and tokens

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Log in with the wrong password | anyone | 401 | 401 | PASS |
| Log in with the RIGHT password after 5 wrong ones (account locked) | anyone | 429 | 429 | PASS |
| List patients with no token | anyone | 401 | 401 | PASS |
| Open the live monitor data with no token | anyone | 401 | 401 | PASS |
| List patients with a token signed with a different secret (forged) | an attacker | 401 | 401 | PASS |
| List patients with an expired token | dr_khan | 401 | 401 | PASS |
| Use an unsigned token that claims to be admin (alg: none) | an attacker | 401 | 401 | PASS |

## A clinician and another clinician's patient

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Read P002's readings (dr_obi's patient) | dr_khan | 403 | 403 | PASS |
| Read P002's alerts | dr_khan | 403 | 403 | PASS |
| Read P002's alert limits | dr_khan | 403 | 403 | PASS |
| Change P002's alert limits | dr_khan | 403 | 403 | PASS |
| Acknowledge P002's alert | dr_khan | 403 | 403 | PASS |
| Open the audit log | dr_khan | 403 | 403 | PASS |
| Delete old data (purge) | dr_khan | 403 | 403 | PASS |

## The patient role

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Read another patient's readings (P003) | patient_p001 | 403 | 403 | PASS |
| Change their own alert limits | patient_p001 | 403 | 403 | PASS |
| List the clinicians' alerts | patient_p001 | 403 | 403 | PASS |
| Open the audit log | patient_p001 | 403 | 403 | PASS |
| Open the live monitor | patient_p001 | 403 | 403 | PASS |
| Read the clinicians' notifications | patient_p001 | 403 | 403 | PASS |

## Bad input

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Save alert limits in the wrong order | dr_khan | 400 | 400 | PASS |
| Ask for a patient that does not exist | dr_khan | 404 | 404 | PASS |

## Dashboard

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Open the patient list without logging in (sent to the login page) | anyone | 302 | 302 | PASS |
| Read the live monitor's data without logging in | anyone | 401 | 401 | PASS |
| Read P001's live latest reading without logging in | anyone | 401 | 401 | PASS |
| Open P002's page | dr_khan | 403 | 403 | PASS |
| Open P002's trend chart | dr_khan | 403 | 403 | PASS |
| Read P002's live latest reading | dr_khan | 403 | 403 | PASS |
| Open the admin page | dr_khan | 403 | 403 | PASS |
| Save limits without the form token (cross-site request forgery) | dr_khan | 400 | 400 | PASS |

## Doors that SHOULD open

| Door | Who knocks | Expected | Got | Result |
|---|---|---|---|---|
| Read their own patient P001's readings | dr_khan | 200 | 200 | PASS |
| Read their own readings | patient_p001 | 200 | 200 | PASS |
| Open the audit log | admin | 200 | 200 | PASS |
| Open the live monitor (own patients only) | dr_khan | 200 | 200 | PASS |
| Send a reading with the right device key | a real device | 200 | 200 | PASS |
| Read their own patient P001's live latest reading on the dashboard | dr_khan | 200 | 200 | PASS |
