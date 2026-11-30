# tools/: evaluation tools

Run from the project folder.

| Tool | Command | What it writes |
|---|---|---|
| Model scorecard | `python -m tools.scorecard` | `docs/results/scorecard.md`, `dropout_before_after.png`, `confusion_matrix.png`: the final model's scores, results by patient group, on 60 brand-new patients, and when one sensor stops working (ADR 4) |
