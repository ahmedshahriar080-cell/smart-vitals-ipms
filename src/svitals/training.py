"""Training and evaluating the Normal / Warning / Critical classifier.

Used by notebooks/02_model_comparison.ipynb and by `python -m svitals.training`. Every score is measured on PATIENTS the
model never saw: readings from one person look alike, so splitting rows at random would be too kind."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import FEATURES
from .vitals import STATUSES

SEED = 42
TARGET_RECALL = 0.90          # my target: recall for Critical on unseen patients


def load_training_frame(path):
    df = pd.read_csv(path)
    return df[df["usable"].astype(bool)].reset_index(drop=True)


def patient_split(df, test_size=0.2, seed=SEED):
    """Indices of (learn, test) rows, keeping every patient entirely on one side."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    return next(splitter.split(df, groups=df["patient_id"]))


def make_models(seed=SEED):
    imp = lambda: SimpleImputer(strategy="median", add_indicator=True)      # fills gaps (R9) and remembers where they were
    return {
        "baseline (always Normal)": DummyClassifier(strategy="most_frequent"),
        "logistic regression": make_pipeline(imp(), StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced")),
        "random forest": make_pipeline(imp(), RandomForestClassifier(n_estimators=100, min_samples_leaf=5, max_features="sqrt",
                                                                     class_weight="balanced_subsample", n_jobs=1, random_state=seed)),
        "gradient boosting": HistGradientBoostingClassifier(max_iter=120, learning_rate=0.1, max_depth=6,
                                                            class_weight="balanced", random_state=seed),
    }


def false_alarms_per_100_normal(y_true, y_pred):
    normal = np.asarray(y_true) == "Normal"
    return float((np.asarray(y_pred)[normal] == "Critical").mean() * 100)


def scores(y_true, y_pred):
    """The measures the brief asks for."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    out = {"accuracy": accuracy_score(y_true, y_pred), "balanced accuracy": balanced_accuracy_score(y_true, y_pred),
           "F1 (macro)": f1_score(y_true, y_pred, labels=STATUSES, average="macro", zero_division=0)}
    for label in STATUSES:
        out[f"precision: {label}"] = precision_score(y_true, y_pred, labels=[label], average=None, zero_division=0)[0]
        out[f"recall: {label}"] = recall_score(y_true, y_pred, labels=[label], average=None, zero_division=0)[0]
    out["false alarms per 100 Normal"] = false_alarms_per_100_normal(y_true, y_pred)
    out["Critical missed"] = int(((y_true == "Critical") & (y_pred != "Critical")).sum())
    out["Critical readings"] = int((y_true == "Critical").sum())
    return {k: (float(v) if not isinstance(v, int) else v) for k, v in out.items()}


def confusion(y_true, y_pred):
    return confusion_matrix(y_true, y_pred, labels=STATUSES)


def predict_with_threshold(model, X, threshold):
    """Critical when P(Critical) reaches the threshold; otherwise the likelier of Normal and Warning."""
    proba = pd.DataFrame(model.predict_proba(X), columns=list(model.classes_))
    pred = np.where(proba["Critical"].values >= threshold, "Critical",
                    np.where(proba["Warning"].values > proba["Normal"].values, "Warning", "Normal"))
    return pred, proba["Critical"].values


def out_of_fold_p_critical(make_model, X, y, groups, folds=4):
    """P(Critical) for every learning patient, from models that never saw that patient."""
    p = np.zeros(len(X))
    for learn, held in GroupKFold(n_splits=folds).split(X, y, groups):
        m = make_model().fit(X.iloc[learn], y.iloc[learn])
        p[held] = m.predict_proba(X.iloc[held])[:, list(m.classes_).index("Critical")]
    return p


def choose_threshold(y_true, p_critical, target=TARGET_RECALL, margin=0.03):
    """The highest threshold whose recall for Critical reaches target + margin on the validation predictions:
    as few false alarms as possible while still catching the Critical readings. (The margin leaves room for new patients.)"""
    is_crit = np.asarray(y_true) == "Critical"
    best = 0.05
    for t in np.round(np.arange(0.05, 0.96, 0.01), 2):
        if (p_critical[is_crit] >= t).mean() >= target + margin:
            best = float(t)
    return best


DROPOUT_VITALS = ["spo2", "heart_rate", "systolic_bp", "temperature"]   # the four core sensors
DROPOUT_FRACTION = 0.25                                               # share of learning patients copied for each sensor


def with_sensor_dropouts(learn_df, fraction=DROPOUT_FRACTION, seed=SEED):
    """ADR 4. The learning readings plus copies in which one core sensor sends nothing for the whole time.
    For each of the four core sensors, a random quarter of the learning patients is copied with that vital missing.
    The labels stay the same: the patient is just as ill when a sensor fails. Copies keep the patient's ID in
    `source_patient`, so cross-validation never puts a patient and its copy on different sides."""
    from .features import drop_vital
    rng = np.random.default_rng(seed)
    parts = [learn_df.assign(source_patient=learn_df["patient_id"])]
    patients = np.sort(learn_df["patient_id"].unique())
    for v in DROPOUT_VITALS:
        chosen = rng.choice(patients, size=int(len(patients) * fraction), replace=False)
        sub = learn_df[learn_df["patient_id"].isin(chosen)]
        copy = drop_vital(sub, v).assign(source_patient=sub["patient_id"])
        copy["patient_id"] = copy["patient_id"] + f"_no_{v}"
        parts.append(copy)
    return pd.concat(parts, ignore_index=True)


def train_final(df, name, learn, seed=SEED, folds=4):
    """The chosen model type, trained on the learning patients plus their sensor-dropout copies, with its Critical
    threshold chosen on out-of-fold predictions of those patients. Returns (model, threshold)."""
    aug = with_sensor_dropouts(df.iloc[learn], seed=seed)
    oof = out_of_fold_p_critical(lambda: make_models(seed)[name], aug[FEATURES], aug["status"], aug["source_patient"], folds)
    threshold = choose_threshold(aug["status"], oof)
    return make_models(seed)[name].fit(aug[FEATURES], aug["status"]), threshold


def run_comparison(df, seed=SEED, folds=4):
    """Fit every model on the learning patients, choose each model's Critical threshold on out-of-fold predictions of the
    learning patients, then score once on the unseen test patients. Returns (results, fitted models, thresholds, test frame)."""
    learn, test = patient_split(df, seed=seed)
    X, y, g = df[FEATURES], df["status"], df["patient_id"]
    X_l, y_l, g_l, X_t, y_t = X.iloc[learn], y.iloc[learn], g.iloc[learn], X.iloc[test], y.iloc[test]
    results, fitted, thresholds = {}, {}, {}
    for name, model in make_models(seed).items():
        model.fit(X_l, y_l)
        fitted[name] = model
        pred = model.predict(X_t)
        results[name] = {"argmax": scores(y_t, pred)}
        if name.startswith("baseline"):
            continue
        oof = out_of_fold_p_critical(lambda n=name: make_models(seed)[n], X_l, y_l, g_l, folds)
        thresholds[name] = choose_threshold(y_l, oof)
        pred_t, p_t = predict_with_threshold(model, X_t, thresholds[name])
        results[name]["tuned"] = scores(y_t, pred_t)
        results[name]["tuned"]["threshold"] = thresholds[name]
    return results, fitted, thresholds, (learn, test)


def main(data_path="data/sim_vitals.csv", out_models="models", out_results="docs/results"):
    import joblib
    from datetime import date
    df = load_training_frame(data_path)
    results, fitted, thresholds, (learn, test) = run_comparison(df)
    # choose: the model with the fewest false alarms among those that reach the recall target on the unseen patients
    ok = {n: r["tuned"] for n, r in results.items() if "tuned" in r and r["tuned"]["recall: Critical"] >= TARGET_RECALL}
    pool = ok or {n: r["tuned"] for n, r in results.items() if "tuned" in r}
    best = min(pool, key=lambda n: pool[n]["false alarms per 100 Normal"]) if ok else max(pool, key=lambda n: pool[n]["recall: Critical"])
    out_models, out_results = Path(out_models), Path(out_results)
    out_models.mkdir(exist_ok=True, parents=True); out_results.mkdir(exist_ok=True, parents=True)
    final, threshold = train_final(df, best, learn)                  # ADR 4: also learns from long sensor dropouts
    test_df = df.iloc[test]
    final_scores = scores(test_df["status"], predict_with_threshold(final, test_df[FEATURES], threshold)[0])
    joblib.dump(final, out_models / "model.joblib", compress=3)
    info = {"name": best, "labels": list(final.classes_), "features": FEATURES, "critical_threshold": threshold,
            "trained": str(date.today()), "sklearn_version": __import__("sklearn").__version__, "train_patients": int(df.iloc[learn]["patient_id"].nunique()),
            "test_patients": int(test_df["patient_id"].nunique()), "target_recall_critical": TARGET_RECALL,
            "trained_with_sensor_dropouts": {"vitals": DROPOUT_VITALS, "fraction_of_patients": DROPOUT_FRACTION},
            "test_scores": final_scores}
    (out_models / "model.json").write_text(json.dumps(info, indent=2))
    (out_results / "metrics.json").write_text(json.dumps({"chosen": best, "results": results,
                                                          "final_model_with_sensor_dropouts": {"threshold": threshold, **final_scores}}, indent=2))
    return best, results


if __name__ == "__main__":
    best, results = main()
    print("chosen:", best)
