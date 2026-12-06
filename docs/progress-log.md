# Progress log

A short, dated summary of the work, in order. The AI declaration is in the [README](../README.md#use-of-ai-tools); where Claude carried out a step at my request, the row says so.

| Date | What I did | Requirements | What blocked me |
|---|---|---|---|
| 11 Nov 2026 | Built the simulator and training data. Trained a first model against a baseline, compared three models and chose gradient boosting with a 0.05 threshold (ADR 1, ADR 2) | R1, R2, R3 | The first model missed too many Critical readings |
| 11 to 13 Nov | Compared four alert rules and tested a 30-minute network outage. Chose confirmed alerts, one per episode, and a phone buffer that sends oldest first (ADR 3). Built the API, the dashboard and the first 55 automatic tests | R4 to R10 | |
| 17 to 24 Nov | First full run on my laptop. Installed Docker Desktop and ran the whole system in Docker. Took the first screenshots. Uploaded the project to a private GitHub repository and checked that `.env` was not uploaded | R2, R7, R8, R9, R11 | `pytest` was not found until I used `python -m pytest`; Docker needed WSL first; Git sign-in only worked with a device code |
| 28 to 30 Nov | Filled in the requirements checklist and the test plan, rewrote the README, drew the architecture diagram | All | Confirming with my tutor that the written piece is a technical report |
| 30 Nov | Built the model scorecard. It showed that a dead blood-pressure sensor made the model call 74 of every 100 Normal readings Critical. Retrained the model on long sensor dropouts, so every dropout case now reaches recall 0.90 (ADR 4) | R3, R9 | |
| 30 Nov | Security door check: 40 checks, all 40 as expected: 34 wrong-person attempts refused (22 of them written to the audit log) and 6 right-person attempts allowed. Carbon estimate (about 1.6 g CO2e per patient-day for 500 patients). Model card, ethics, security, privacy and sustainability grid, first hazard log | R5, R7, Output 3 | |
| 30 Nov to 3 Dec | Designed and refined the dashboard: observation-chart idea, three-colour scheme, Ward Overview with one patient at a time, alert lines with an Acknowledge button, alert pop-ups, sign-in page, keyboard access, Inter font. Wrote the design specification (`docs/design-system.md`) and a screenshot tool | R4, R5, R6, R8 | |
| 1 Dec | Checked the project against the Week 11 marking slides. Added `tools/demo.py` so the live demo's two moments (a Critical alert, a silent sensor with no false alert) happen on cue. Fixed the live feed stopping after 1 hour | R1, R2, R4, R9 | |
| 2 Dec | Full project audit with fixes (carried out with Claude), each with a new test: phone clocks far ahead, the data purge, and related checks. Added a safety floor so the model can never show a reading as less serious than the points rule. Cut the demo ward to 5 to 6 patients | R4 to R9 | |
| 3 Dec | A reviewer found that the model had been chosen using the 30 test patients. Claude corrected the selection code at my request to use validation only, re-ran notebook 02 and ran the independent evaluation on 120 new patients (recall for Critical 0.973). Docker run and screenshot 10 on my computer | R3, R6, R11 | |
| 4 to 5 Dec | Final corrections made by Claude at my request: updated the ethics checklist, hazard log, model card and report to the independent evaluation figures. Report brought to 1,999 words. Final Docker run: three containers up, API healthy, door check 40 of 40 | R3, R7, R9, R11 | |
| 6 Dec | Final audit, carried out by Claude at my request: all 79 tests pass; evaluation, scorecard, door check and carbon estimate re-run and match the saved results. Wording changed from "NEWS2-style" to "NEWS2-inspired" (not official or clinically validated NEWS2). Presentation rebuilt as a short, simple deck with a live demo | R11 | |

Test count over time: 55, 58, 63, 66, 68, 69 and finally **79** automatic tests, all passing.
