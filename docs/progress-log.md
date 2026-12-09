# Project Development Progress Log

This document provides a chronological record of the Smart Vitals project, covering development milestones, technical decisions, implementation, challenges, testing and final improvements.

| Date | Development activities | Requirements | Challenges encountered |
|---|---|---|---|
| 11 Nov 2026 | Built the simulator and training data. Trained an initial model against a baseline, compared three models and selected gradient boosting with a 0.05 threshold (ADR 1, ADR 2). | R1, R2, R3 | The first model missed too many Critical readings. |
| 11 to 13 Nov | Compared four alert rules and tested a 30-minute network outage. Selected confirmed alerts, one per episode, and a phone buffer that sends the oldest readings first (ADR 3). Built the API, dashboard and first 55 automated tests. | R4 to R10 | |
| 17 to 24 Nov | Completed the first full system run on my laptop. Installed Docker Desktop and ran the system in Docker. Captured the initial screenshots. Uploaded the project to a private GitHub repository and checked that `.env` was not uploaded. | R2, R7, R8, R9, R11 | Pytest was not found until I used `python -m pytest`. Docker required WSL, and Git sign-in required a device code. |
| 28 to 30 Nov | Completed the requirements checklist and test plan, updated the README and created the system architecture diagram. | All | Confirming with my tutor that the written submission was a technical report. |
| 30 Nov | Developed the model scorecard. Identified that a failed blood-pressure sensor caused the model to classify 74 out of 100 Normal readings as Critical. Retrained the model on long sensor dropouts, achieving recall of at least 0.90 across dropout cases (ADR 4). | R3, R9 | |
| 30 Nov | Completed 40 security checks, all with expected results: 34 unauthorised attempts refused, including 22 recorded in the audit log, and six authorised attempts allowed. Estimated carbon emissions at approximately 1.6 g CO2e per patient-day for 500 patients. Prepared the model card, ethics, security, privacy and sustainability grid, and initial hazard log. | R5, R7, Output 3 | |
| 30 Nov to 3 Dec | Designed and refined the dashboard, including the observation-chart layout, three-colour scheme, single-patient Ward Overview, alert acknowledgement, alert pop-ups, sign-in page, keyboard accessibility and Inter font. Prepared the design specification (`docs/design-system.md`) and screenshot tool. | R4, R5, R6, R8 | |
| 1 Dec | Reviewed the project against the Week 11 marking slides. Added `tools/demo.py` to demonstrate a Critical alert and a silent sensor without triggering a false alert. Fixed the live feed stopping after one hour. | R1, R2, R4, R9 | |
| 2 Dec | A full project audit was completed, with corrections and additional tests covering phone clock discrepancies, data purging and related checks. A safety floor was added to prevent the model from assigning a lower severity than the points-based rule. The demonstration ward was reduced to six patients. | R4 to R9 | |
| 3 Dec | Following a review, the model selection process was corrected to use validation data only rather than the 30 test patients. Notebook 02 was rerun, followed by an independent evaluation on 120 new patients, achieving Critical recall of 0.973. Completed the Docker run and captured screenshot 10 on my computer. | R3, R6, R11 | |
| 4 to 5 Dec | The ethics checklist, hazard log, model card and technical report were updated to match the independent evaluation results. The report was finalised at 1,999 words. Completed the final Docker run with three running containers, a healthy API and 40 successful security checks. | R3, R7, R9, R11 | |
| 6 Dec | Final project verification was completed. All 79 automated tests passed. The evaluation, scorecard, security checks and carbon estimate were rerun and matched the saved results. Terminology was updated from NEWS2-style to NEWS2-inspired to clarify that the system is not official or clinically validated NEWS2. The presentation was reorganised into a concise format with a live demonstration. | R11 | |

## Testing Progress

The number of automated tests increased throughout development:

55 → 58 → 63 → 66 → 68 → 69 → 79

The final recorded verification confirmed **79 automated tests passing with zero failures**.

The activities recorded between 2 and 6 December included AI assistance with auditing, corrections, documentation and verification.