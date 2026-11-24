"""Loading the saved model and turning its probabilities into a status."""
import json
from pathlib import Path

import joblib
import numpy as np

from .features import FEATURES


def load_model(path, retrain_if_needed=True):
    """Returns (model, info). `info` is the JSON file next to the model: labels, features, Critical threshold.

    A saved scikit-learn model only loads safely with the SAME scikit-learn version that saved it. If the version
    differs (or the file is missing or will not load), the model is trained again from data/sim_vitals.csv, which
    takes about a minute, and saved, so the system starts on any computer."""
    import sklearn
    path = Path(path)
    info_path = path.with_suffix(".json")
    try:
        info = json.loads(info_path.read_text())
        if info.get("sklearn_version") != sklearn.__version__:
            raise RuntimeError(f"model saved with scikit-learn {info.get('sklearn_version')}, this computer has {sklearn.__version__}")
        return joblib.load(path), info
    except Exception as problem:                      # missing file, other version, or a pickle that will not load
        if not retrain_if_needed:
            raise
        from .training import main as train
        root = path.resolve().parent.parent
        print(f"[svitals] Saved model not usable ({problem}). Training it again: about a minute...", flush=True)
        train(root / "data" / "sim_vitals.csv", path.parent, root / "docs" / "results")
        return joblib.load(path), json.loads(info_path.read_text())


def classify(model, info, features_row):
    """features_row: a one-row DataFrame with the FEATURES columns.
    Returns (status, probabilities by label). Critical is chosen when P(Critical) reaches the saved threshold
    (picked on validation patients to catch at least 90% of Critical readings), otherwise the likeliest label."""
    proba = model.predict_proba(features_row[FEATURES])[0]
    labels = list(model.classes_)
    p = dict(zip(labels, [float(x) for x in proba]))
    if p.get("Critical", 0.0) >= info.get("critical_threshold", 0.5):
        return "Critical", p
    rest = {k: v for k, v in p.items() if k != "Critical"}
    return max(rest, key=rest.get), p
