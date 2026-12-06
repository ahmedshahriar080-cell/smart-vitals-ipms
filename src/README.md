# src/svitals/: shared code

Functions used by the simulator, the API and the notebooks, so all three work the same way.

| File | What it does |
|---|---|
| `vitals.py` | The vital signs, their units and what a real sensor can report |
| `risk.py` | R1: Low, Medium or High risk from conditions, age and hospital admissions |
| `cleaning.py` | R9: missing and impossible values become gaps with a flag, never real measurements |
| `labels.py` | The NEWS2-inspired points rule that labels readings Normal, Warning or Critical |
| `features.py` | Model inputs: the cleaned vitals plus the last 5 readings (the same code for training and live use), and `drop_vital` for a dead sensor |
| `training.py` | Trains and compares the models; chooses each threshold and the model on validation only (out-of-fold predictions of the learning patients, with a tie rule for the smaller file: ADR 2); then trains the final model with sensor-dropout copies (ADR 4) |
| `model_io.py` | Loads the saved model and turns its probabilities into a status |
| `alerts.py` | The alert rule: 2 Critical readings in a row, or one at least 90% sure; one alert per episode |
| `explain.py` | Why a reading alerted: the vitals outside safe ranges, and the model's confidence |
