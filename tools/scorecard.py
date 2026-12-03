"""Model scorecard (Output 4): the final model on the 30 held-out (development) patients, by patient group, on 60 other patients,
and when one sensor stops working for the whole time. It compares the final model (ADR 4: also trained on long
sensor dropouts) with the same model type trained without them (ADR 2), and counts the alerts a clinician would get.

Run:  python -m tools.scorecard        (about a minute)
Writes docs/results/scorecard.md, docs/results/dropout_before_after.png and docs/results/confusion_matrix.png."""
from collections import defaultdict
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from svitals.alerts import AlertPolicy, new_state, update_alert_state
from svitals.features import FEATURES, drop_vital
from svitals.labels import label_frame
from svitals.model_io import load_model
from svitals.training import (DROPOUT_VITALS, SEED, confusion, load_training_frame, make_models, patient_split,
                              predict_with_threshold, scores)
from svitals.vitals import STATUSES

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"spo2": "SpO2", "heart_rate": "heart rate", "systolic_bp": "blood pressure", "temperature": "temperature"}
BEFORE, FINAL = "before (ADR 2)", "final (ADR 4)"
BLUE, ORANGE, INK, MUTED = "#257de0", "#f47230", "#191919", "#666666"     # validated categorical slots 1 and 2


# ---------- models ----------
def load_all(df, learn):
    """The final model the API uses, the same model type trained without dropouts (as chosen in ADR 2), and the two
    other model types from notebook 02 with their thresholds (docs/results/metrics.json)."""
    final, info = load_model(ROOT / "models" / "model.joblib")
    X, y = df.iloc[learn][FEATURES], df.iloc[learn]["status"]
    models = {FINAL: (final, info["critical_threshold"]),
              BEFORE: (make_models(SEED)[info["name"]].fit(X, y), 0.05)}
    for name, t in {"random forest": 0.21, "logistic regression": 0.13}.items():
        models[name] = (make_models(SEED)[name].fit(X, y), t)
    return models, info


def rule_predict(frame):
    """The points rule applied straight to the measured values, with no model (a missing vital scores 0)."""
    return np.asarray(label_frame(frame)[1]).astype(str)


def short(y, pred):
    s = scores(y, pred)
    return {"recall: Critical": round(s["recall: Critical"], 3), "false alarms per 100 Normal": round(s["false alarms per 100 Normal"], 2),
            "Critical missed": s["Critical missed"]}


# ---------- alerts (the same counting as notebook 03) ----------
def episodes(g, gap=10):
    out = []
    for m in g.loc[g["status"] == "Critical", "minute"].values:
        if out and m - out[-1][1] <= gap:
            out[-1][1] = int(m)
        else:
            out.append([int(m), int(m)])
    return out


def alert_counts(frame, pred, p, policy=AlertPolicy(), lead=10):
    """Runs the API's alert rule over each patient's readings. Returns episodes found, missed and false alerts."""
    t = frame.assign(pred=pred, p=p).sort_values(["patient_id", "minute"])
    eps = {pid: episodes(g) for pid, g in t.groupby("patient_id")}
    intervals = defaultdict(list)
    for pid, g in t.groupby("patient_id"):
        state, opened = new_state(), None
        for minute, status, prob in zip(g["minute"], g["pred"], g["p"]):
            state, fire = update_alert_state(state, status, prob, policy)
            if fire:
                opened = int(minute)
            elif opened is not None and not state["episode_open"]:
                intervals[pid].append((opened, int(minute))); opened = None
        if opened is not None:
            intervals[pid].append((opened, int(g["minute"].max())))
    n_eps = sum(len(e) for e in eps.values())
    found = sum(1 for pid, ee in eps.items() for s, e in ee if any(a <= e + 3 and c >= s - lead for a, c in intervals.get(pid, [])))
    false = sum(1 for pid, iv in intervals.items() for a, c in iv if not any(a <= e + 5 and c >= s - lead for s, e in eps.get(pid, [])))
    return {"episodes": n_eps, "found": found, "missed": n_eps - found, "false alerts": false,
            "alerts": sum(len(iv) for iv in intervals.values())}


# ---------- figures ----------
def before_after_chart(recall, alarms, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cases = list(recall.index)
    labels = [c.replace(" drops out", "\ndrops out") for c in cases]
    x, w = np.arange(len(cases)), 0.36
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150)
    panels = ((axes[0], recall, "Critical readings caught (recall)", "{:.2f}", (0, 1.12)),
              (axes[1], alarms, "False alarms per 100 Normal readings", "{:.1f}", None))
    for ax, table, title, fmt, ylim in panels:
        for i, (col, colour) in enumerate(((BEFORE, ORANGE), (FINAL, BLUE))):
            vals = table[col].astype(float).values
            bars = ax.bar(x + (i - 0.5) * w, vals, w - 0.02, color=colour, label=col)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_xticks(x, labels, fontsize=8, color=INK)
        ax.set_title(title, fontsize=10, loc="left", color=INK)
        ax.tick_params(axis="y", labelsize=8, colors=MUTED)
        ax.grid(axis="y", color="#e6e6e6", lw=0.6); ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#cccccc")
        if ylim:
            ax.set_ylim(*ylim)
    axes[0].axhline(0.90, color=MUTED, lw=1, ls="--", label="my target: recall 0.90")
    axes[1].set_ylim(0, max(10, float(alarms[[BEFORE, FINAL]].values.max()) * 1.1))
    handles, labels_ = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels_, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("My model when one sensor sends nothing for the whole time: before and after training on sensor dropouts "
                 "(30 held-out patients: development results)", fontsize=10, x=0.01, ha="left", color=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(path); plt.close(fig)


def confusion_figure(y, pred, threshold, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cm = confusion(y, pred)
    fig, ax = plt.subplots(figsize=(4.8, 4.2), dpi=150)
    ax.imshow(cm, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", fontsize=10, color="white" if cm[i, j] > cm.max() / 2 else INK)
    ax.set_xticks(range(3), STATUSES); ax.set_yticks(range(3), STATUSES)
    ax.set_xlabel("model says"); ax.set_ylabel("true status")
    ax.set_title(f"Final model, Critical if P >= {threshold}\n30 held-out patients (development), {len(y):,} readings", fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


# ---------- main ----------
def main():
    sys.stdout.reconfigure(errors="replace")       # never crash on a character the terminal cannot show
    from simulator.generator import simulate_cohort, to_training_frame
    df = load_training_frame(ROOT / "data" / "sim_vitals.csv")
    learn, test_idx = patient_split(df)
    test = df.iloc[test_idx].copy()
    y = test["status"].values
    models, info = load_all(df, learn)
    out = ROOT / "docs" / "results"

    final, t_final = models[FINAL]
    pred_final, _ = predict_with_threshold(final, test[FEATURES], t_final)
    full = scores(y, pred_final)
    headline = pd.Series({k: full[k] for k in ("accuracy", "balanced accuracy", "F1 (macro)", "precision: Critical", "recall: Critical",
                                               "false alarms per 100 Normal", "Critical missed")}).round(3).to_frame("final model")
    confusion_figure(y, pred_final, t_final, out / "confusion_matrix.png")

    groups = {"Low risk": test["risk_level"] == 1, "Medium risk": test["risk_level"] == 2, "High risk": test["risk_level"] == 3,
              "no diabetes": test["diabetic"] == 0, "diabetes": test["diabetic"] == 1}
    by_group = {}
    for name, mask in groups.items():
        n_crit = int((y[mask.values] == "Critical").sum())
        by_group[name] = {"patients": int(test.loc[mask, "patient_id"].nunique()), "Critical readings": n_crit,
                          **short(y[mask.values], pred_final[mask.values]), "one reading moves recall by": f"{100 / max(n_crit, 1):.1f} points"}
    by_group = pd.DataFrame(by_group).T

    fresh = to_training_frame(simulate_cohort(60, 600, seed=2024))
    fresh = fresh[fresh["usable"]]
    fresh_row = short(fresh["status"].values, predict_with_threshold(final, fresh[FEATURES], t_final)[0])

    frames = {"no dropout": test, **{f"{NAMES[v]} drops out": drop_vital(test, v) for v in DROPOUT_VITALS}}
    recall, alarms, alerts = {}, {}, {}
    for case, frame in frames.items():
        row_r, row_a = {}, {}
        for name, (m, t) in models.items():
            pred, p = predict_with_threshold(m, frame[FEATURES], t)
            s = short(y, pred); row_r[name], row_a[name] = s["recall: Critical"], s["false alarms per 100 Normal"]
            if name in (BEFORE, FINAL):
                a = alert_counts(frame, pred, p)
                alerts.setdefault(case, {}).update({f"{name}: episodes found": f"{a['found']} of {a['episodes']}", f"{name}: false alerts": a["false alerts"]})
        s = short(y, rule_predict(frame)); row_r["points rule, no model"], row_a["points rule, no model"] = s["recall: Critical"], s["false alarms per 100 Normal"]
        recall[case], alarms[case] = row_r, row_a
    recall, alarms, alerts = pd.DataFrame(recall).T, pd.DataFrame(alarms).T, pd.DataFrame(alerts).T
    before_after_chart(recall, alarms, out / "dropout_before_after.png")

    md = ["# Model scorecard", "",
          f"The final model ({info['name']}, Critical if P >= {t_final}, trained with sensor dropouts: ADR 4) on {len(test):,} readings "
          f"from {test['patient_id'].nunique()} held-out patients ({int((y == 'Critical').sum()):,} truly Critical). Made by `python -m tools.scorecard`.", "",
          "**These are development results.** No model was trained on these patients, but their results were looked at while choosing the model "
          "(until 3 December 2026), the alert rule (ADR 3), the safety floor and dropout training (ADR 4), so they are not an independent test. "
          "**The independent result is in [`independent_evaluation.md`](independent_evaluation.md)**: 120 new patients, run once on the frozen system.", "",
          "## Headline", "", headline.to_markdown(), "",
          f"On **60 other patients** (simulated with a different seed and used for no choice in the code, but their result was seen during development): recall for Critical {fresh_row['recall: Critical']}, "
          f"{fresh_row['false alarms per 100 Normal']} false alarms per 100 Normal readings.", "",
          "![Confusion matrix](confusion_matrix.png)", "",
          "## By patient group", "", "Small groups give shaky numbers, so the last column says how much one reading moves the recall.", "",
          by_group.to_markdown(), "",
          "## When one sensor stops working", "",
          "The vital is missing from every test reading, as if that sensor sent nothing for the whole 10 hours. The labels still come from "
          "the true values: the patient is just as ill. \"Before\" is the same model type trained without sensor dropouts (ADR 2); \"final\" "
          "also learned from them (ADR 4).", "",
          "**Recall for Critical** (higher is better):", "", recall.to_markdown(), "",
          "**False alarms per 100 Normal readings** (lower is better). A model can catch more Critical readings by calling far more readings "
          "Critical, so read both tables together:", "", alarms.to_markdown(), "",
          "**Alerts a clinician would get** with the API's alert rule (2 Critical in a row, or one at least 90% sure; one alert per episode), "
          "in 300 patient-hours:", "", alerts.to_markdown(), "",
          "![Before and after training on sensor dropouts](dropout_before_after.png)", ""]
    (out / "scorecard.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
