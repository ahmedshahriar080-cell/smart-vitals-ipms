"""Independent evaluation: the frozen system on new patients that no development decision has seen.

Why it exists (3 December 2026). A review found that the model had been chosen by its results on the 30 test patients.
The alert rule (ADR 3), the safety floor and training on sensor dropouts (ADR 4) were also judged on those patients.
Their results are therefore development results, not an independent test, even though no model was trained on them.

This tool makes a NEW cohort. Its size and seed were written here before it was first run, and it is used for nothing
else:  120 patients, 10 hours each, simulator seed 20261203 (a seed used nowhere else in the project).

It runs on the frozen system and tunes nothing: models/model.joblib with its Critical threshold, the safety floor (the
points rule may raise a status, never lower it) and the API's alert rule. The 30 held-out patients are scored the same
way, for comparison only.

Limit: the new patients come from the same simulator. The result is independent of every development decision, but it
says nothing about real patients or real sensors.

Run:  python -m tools.independent_evaluation      (about a minute; --figure-only redraws the chart from the saved results)
Writes docs/results/independent_evaluation.md, docs/results/independent_evaluation.json and
docs/results/confusion_matrix_independent.png."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from svitals.features import FEATURES
from svitals.model_io import load_model
from svitals.training import confusion, load_training_frame, patient_split, predict_with_threshold, scores
from svitals.vitals import STATUSES
from tools.scorecard import alert_counts, rule_predict

ROOT = Path(__file__).resolve().parents[1]
NEW_PATIENTS, NEW_MINUTES, NEW_SEED = 120, 600, 20261203          # fixed before the first run; never change them
RANK = {"Normal": 0, "Warning": 1, "Critical": 2}


def with_safety_floor(pred, frame):
    """The API's safety floor: the points rule may raise the model's status, never lower it."""
    rule = rule_predict(frame)
    return np.where([RANK[r] > RANK[m] for r, m in zip(rule, pred)], rule, pred)


def evaluate(frame, model, threshold):
    y = frame["status"].values
    pred, p = predict_with_threshold(model, frame[FEATURES], threshold)
    system = with_safety_floor(pred, frame)
    out = {"patients": int(frame["patient_id"].nunique()), "readings": int(len(frame)),
           "Critical readings": int((y == "Critical").sum()),
           "model": scores(y, pred), "model + safety floor": scores(y, system),
           "alerts (model + safety floor)": alert_counts(frame, system, p),
           "confusion (model + safety floor)": confusion(y, system).tolist()}
    groups = {"Low risk": frame["risk_level"] == 1, "Medium risk": frame["risk_level"] == 2, "High risk": frame["risk_level"] == 3,
              "no diabetes": frame["diabetic"] == 0, "diabetes": frame["diabetic"] == 1}
    out["by group (model + safety floor)"] = {
        name: {"patients": int(frame.loc[m, "patient_id"].nunique()), "Critical readings": int((y[m.values] == "Critical").sum()),
               "recall: Critical": scores(y[m.values], system[m.values])["recall: Critical"]}
        for name, m in groups.items()}
    return out, y, system


def figure_title(threshold, readings):
    return f"Final system: model (Critical if P >= {threshold})\n+ safety floor, {NEW_PATIENTS} new patients, {readings:,} readings"


def confusion_figure(cm, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cm = np.asarray(cm)
    fig, ax = plt.subplots(figsize=(4.8, 4.2), dpi=150)
    ax.imshow(cm, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", fontsize=10, color="white" if cm[i, j] > cm.max() / 2 else "#191919")
    ax.set_xticks(range(3), STATUSES); ax.set_yticks(range(3), STATUSES)
    ax.set_xlabel("system says"); ax.set_ylabel("true status")
    ax.set_title(title, fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def main(run_new=True):
    sys.stdout.reconfigure(errors="replace")
    from simulator.generator import simulate_cohort, to_training_frame
    model, info = load_model(ROOT / "models" / "model.joblib")
    t = info["critical_threshold"]
    df = load_training_frame(ROOT / "data" / "sim_vitals.csv")
    _, test = patient_split(df)
    held = df.iloc[test].reset_index(drop=True)
    results = {"held-out 30 (development)": evaluate(held, model, t)[0]}
    if run_new:
        new = to_training_frame(simulate_cohort(NEW_PATIENTS, NEW_MINUTES, seed=NEW_SEED))
        new = new[new["usable"]].reset_index(drop=True)
        results["new 120 (independent)"], y, system = evaluate(new, model, t)
        out = ROOT / "docs" / "results"
        confusion_figure(confusion(y, system), out / "confusion_matrix_independent.png", figure_title(t, len(y)))
        (out / "independent_evaluation.json").write_text(json.dumps({"model": info["name"], "critical_threshold": t,
                                                                     "new cohort": {"patients": NEW_PATIENTS, "minutes": NEW_MINUTES, "seed": NEW_SEED},
                                                                     "results": results}, indent=2))
        (out / "independent_evaluation.md").write_text(report(results, info), encoding="utf-8")
    return results


def report(results, info):
    cols = list(results)
    def row(label, f):
        return f"| {label} | " + " | ".join(f(results[c]) for c in cols) + " |"
    pct = lambda v: f"{v:.3f}"
    a = lambda r: r["alerts (model + safety floor)"]
    lines = ["# Independent evaluation", "",
             "Made by `python -m tools.independent_evaluation`. The final system, frozen: "
             f"{info['name']}, Critical if P(Critical) >= {info['critical_threshold']}, plus the safety floor and the alert rule.", "",
             "**Why two columns.** The 30 held-out patients were never used for training, but their results were looked at while "
             "choosing the model (until 3 December 2026), the alert rule (ADR 3), the safety floor and training on sensor dropouts "
             "(ADR 4). So they are a development test, not an independent one. The 120 new patients were simulated afterwards "
             f"(seed {NEW_SEED}, fixed before the first run, used for nothing else), and the frozen system was run on them once.", "",
             "**Limit.** Both columns come from the same simulator. The new column is independent of every development decision, "
             "but not of the simulator's assumptions, so it says nothing about real patients or real sensors.", "",
             "| Measure | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols),
             row("Patients", lambda r: str(r["patients"])),
             row("Readings", lambda r: f"{r['readings']:,}"),
             row("Critical readings", lambda r: f"{r['Critical readings']:,}"),
             row("Recall: Critical, model alone", lambda r: pct(r["model"]["recall: Critical"])),
             row("Recall: Critical, model + safety floor", lambda r: pct(r["model + safety floor"]["recall: Critical"])),
             row("Critical missed, model + safety floor", lambda r: str(r["model + safety floor"]["Critical missed"])),
             row("Precision: Critical, model + safety floor", lambda r: pct(r["model + safety floor"]["precision: Critical"])),
             row("False alarms per 100 Normal, model + safety floor", lambda r: f"{r['model + safety floor']['false alarms per 100 Normal']:.2f}"),
             row("Accuracy, model + safety floor", lambda r: pct(r["model + safety floor"]["accuracy"])),
             row("F1 (macro), model + safety floor", lambda r: pct(r["model + safety floor"]["F1 (macro)"])),
             row("Critical episodes found by an alert", lambda r: f"{a(r)['found']} of {a(r)['episodes']}"),
             row("False alerts", lambda r: str(a(r)["false alerts"])), "",
             "![Confusion matrix, new patients](confusion_matrix_independent.png)", "",
             "## Recall for Critical by patient group (model + safety floor)", "",
             "| Group | " + " | ".join(f"{c}: patients" for c in cols) + " | " + " | ".join(f"{c}: recall" for c in cols) + " |",
             "|---|" + "---|" * (2 * len(cols))]
    for g in results[cols[0]]["by group (model + safety floor)"]:
        lines.append(f"| {g} | " + " | ".join(str(results[c]["by group (model + safety floor)"][g]["patients"]) for c in cols) + " | "
                     + " | ".join(pct(results[c]["by group (model + safety floor)"][g]["recall: Critical"]) for c in cols) + " |")
    return "\n".join(lines) + "\n"


def redraw_figure():
    """Redraws the confusion matrix from the saved results, without running the evaluation again."""
    saved = json.loads((ROOT / "docs" / "results" / "independent_evaluation.json").read_text())
    r = saved["results"]["new 120 (independent)"]
    confusion_figure(r["confusion (model + safety floor)"], ROOT / "docs" / "results" / "confusion_matrix_independent.png",
                     figure_title(saved["critical_threshold"], r["readings"]))


if __name__ == "__main__":
    if "--figure-only" in sys.argv:
        redraw_figure(); sys.exit()
    for name, r in main().items():
        s, a = r["model + safety floor"], r["alerts (model + safety floor)"]
        print(f"{name}: recall {r['model']['recall: Critical']:.3f} (model) / {s['recall: Critical']:.3f} (with floor), "
              f"{s['false alarms per 100 Normal']:.2f} false alarms per 100 Normal, episodes {a['found']} of {a['episodes']}, false alerts {a['false alerts']}")
