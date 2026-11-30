# Progress log

What I did, what came next and what blocked me, in date order. AI help is declared in the [README](../README.md#use-of-ai-tools).

| Date | What I did | Requirements | What was next | What blocked me |
|---|---|---|---|---|
| 11 Nov 2026 | Built the simulator and the training data; first model against a baseline; compared three models and chose gradient boosting with a 0.05 threshold (ADR 1, ADR 2) | R1, R2, R3 | Alert rule and network outages | The first model missed too many Critical readings |
| 11 to 13 Nov | Compared four alert rules and tested a 30-minute network outage; chose confirmed alerts, one per episode, and a phone buffer that sends oldest first (ADR 3). Built the API, the dashboard and 55 automatic tests | R4 to R10 | Run everything on my own laptop | |
| 17 Nov | First full run on my laptop. Fixed repeated message IDs between runs and a squashed trend chart | R2, R8, R9 | Screenshots | `pytest` was not found until I used `python -m pytest` |
| 23 Nov | Took screenshots 1 to 9; installed Docker Desktop and WSL; ran the whole system in Docker (screenshot 10) | R11 | GitHub | Docker needed WSL first |
| 24 Nov | Uploaded the project to a private GitHub repository and checked `.env` was not uploaded; new dashboard design; retook screenshots 1 to 7 | R7, R8 | Evidence for the report | Git sign-in only worked with a device code |
| 28 to 30 Nov | Filled in the requirements checklist and the test plan; rewrote the README; drew the architecture diagram | All | Model card, carbon estimate, ethics grid, then the report | Confirm with my tutor: technical report or learning journal |
| 30 Nov | Built the model scorecard. It showed a dead blood pressure sensor made the model call 74 of every 100 Normal readings Critical. Retrained the model on long sensor dropouts: every dropout case now reaches recall 0.90 (ADR 4); 58 tests pass | R3, R9 | Security door check, carbon estimate, model card | |
| 30 Nov | Security door check: 32 attempts on the API and dashboard; all 28 wrong-person attempts refused and logged, all 4 right-person attempts allowed | R5, R7 | Carbon estimate, model card, ethics grid | |
| 30 Nov | Carbon estimate (SCI): about 1.6 g CO2e per patient-day for 500 patients; the model is about 1% of the energy, the server and making it are the rest | Output 3 | Model card, ethics grid | |
| 30 Nov | Model card: intended use, results, weaker groups (diabetes, high risk), sensor dropouts and known limits | Output 3, LO3 | Ethics grid, then the report | |
