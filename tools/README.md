# tools/: evaluation tools

Run from the project folder.

| Tool | Command | What it writes |
|---|---|---|
| Model scorecard | `python -m tools.scorecard` | `docs/results/scorecard.md`, `dropout_before_after.png`, `confusion_matrix.png`: the final model's scores, results by patient group, on 60 brand-new patients, and when one sensor stops working (ADR 4) |
| Try the doors | `python -m tools.try_the_doors` | `docs/results/try_the_doors.md`: 32 attempts to get in as the wrong person (no key, forged or expired tokens, another clinician's patient, the patient role, the admin pages, no form token) and 4 that should get in. Uses a throw-away copy of the system |
