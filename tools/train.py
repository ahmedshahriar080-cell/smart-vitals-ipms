"""Retrain the model the API uses, from the project folder:  python -m tools.train

Runs `svitals.training.main()`: compares the models on the 120 learning patients (validation only), applies the tie
rule (ADR 2), trains the chosen one with the sensor-dropout copies (ADR 4) and writes models/model.joblib,
models/model.json and docs/results/metrics.json. With the same data and library versions the file comes out byte for
byte the same, so the choice can be checked by anyone."""
from pathlib import Path

from svitals.training import main as train

if __name__ == "__main__":
    best, _ = train()
    size = (Path(__file__).resolve().parents[1] / "models" / "model.joblib").stat().st_size
    print(f"chosen: {best}; models/model.joblib is {size:,} bytes ({size / 1024:.0f} KB)")
