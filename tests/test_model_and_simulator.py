"""R3 (the model) and R2 / R9 (the simulator and the edge device)."""
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from simulator.edge import EdgeDevice
from simulator.generator import simulate_cohort, to_messages, to_training_frame
from svitals.features import FEATURES
from svitals.model_io import classify, load_model
from tests.helpers import ROOT

START = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)


def load():
    return load_model(ROOT / "models" / "model.joblib")


def test_model_answers_with_a_known_label_and_has_a_threshold():
    model, info = load()
    row = pd.DataFrame([{f: 0.0 for f in FEATURES}])
    status, p = classify(model, info, row)
    assert status in info["labels"] and abs(sum(p.values()) - 1) < 1e-6
    assert 0 < info["critical_threshold"] < 1


def test_t7_model_copes_with_a_missing_reading():
    """R9: a sensor dropout must not crash the model."""
    model, info = load()
    row = pd.DataFrame([{f: np.nan for f in FEATURES}])
    row.loc[0, ["heart_rate", "spo2", "systolic_bp", "temperature", "risk_level", "diabetic"]] = [72, 97, 120, 36.7, 1, 0]
    assert classify(model, info, row)[0] in info["labels"]


def test_t2_model_beats_baseline_on_unseen_patients_and_reaches_the_target():
    """R3: a brand-new cohort (different seed, so different patients) the model has never seen."""
    from svitals.training import TARGET_RECALL, predict_with_threshold, scores
    model, info = load()
    df = to_training_frame(simulate_cohort(60, 600, seed=2026))
    df = df[df["usable"]].reset_index(drop=True)
    pred, _ = predict_with_threshold(model, df[FEATURES], info["critical_threshold"])
    s = scores(df["status"], pred)
    assert s["recall: Critical"] >= TARGET_RECALL - 0.05, s          # a fresh cohort moves the score a little: allow 5 points
    assert s["F1 (macro)"] > 0.31 + 0.2                              # the always-Normal baseline scores about 0.31


def test_the_model_is_chosen_on_validation_never_on_the_test_patients():
    """The choice reads only the learning patients' out-of-fold (validation) scores. Here the test scores point the other
    way, and the choice must not follow them; near-equal false alarms are a tie that goes to the smaller model file."""
    from svitals.training import choose_model
    def r(val_recall, val_fa, kb, test_recall, test_fa):
        return {"validation": {"recall: Critical": val_recall, "false alarms per 100 Normal": val_fa, "model KB": kb},
                "tuned": {"recall: Critical": test_recall, "false alarms per 100 Normal": test_fa}}
    results = {"big": r(0.93, 0.45, 5000, 0.80, 9.0), "small": r(0.92, 0.48, 400, 0.80, 9.0),
               "test favourite": r(0.85, 0.10, 100, 0.99, 0.01), "baseline": {"argmax": {}}}
    assert choose_model(results) == "small"                              # 0.48 is within 0.1 of 0.45: the smaller file wins
    results["small"]["validation"]["false alarms per 100 Normal"] = 0.70
    assert choose_model(results) == "big"                                # no longer a tie: the fewest false alarms win


def test_t1_simulator_makes_the_readings_and_the_problems_it_promises():
    cohort = simulate_cohort(10, 10, seed=1)
    assert len(cohort) == 100 and cohort["patient_id"].nunique() == 10


def test_simulated_problems_appear_at_roughly_the_stated_rates():
    cohort = simulate_cohort(60, 300, seed=11)
    n = len(cohort)
    missing = cohort["heart_rate"].isna().mean()
    glitches = ((cohort["heart_rate"] > 220) | (cohort["heart_rate"] < 20)).mean()
    assert 0.005 < missing < 0.06 and 0.0005 < glitches < 0.02
    msgs = to_messages(cohort, START, seed=3)
    assert len(msgs) > n                                              # duplicates were added
    assert len({m["message_id"] for m in msgs}) == n                  # but every duplicate keeps its message id
    late = np.mean([(m["_arrives"] - datetime.fromisoformat(m["measured_at"])).total_seconds() >= 120 for m in msgs])
    assert 0.005 < late < 0.06


def test_labels_come_from_true_values_so_sensor_noise_can_fool_the_model():
    cohort = simulate_cohort(30, 300, seed=4)
    assert set(cohort["status"].unique()) <= {"Normal", "Warning", "Critical"}
    assert (cohort["status"] == "Critical").mean() > 0.005


def _fill_edge(**options):
    sent, up = [], {"ok": False}

    def send(m):
        if not up["ok"]:
            return False
        sent.append(m["message_id"])
        return True

    edge = EdgeDevice(send, **options)
    base = dict(heart_rate=72, spo2=97, systolic_bp=120, diastolic_bp=78, temperature=36.7)
    for i in range(3):
        edge.submit({"message_id": f"n{i}", "patient_id": "P1", **base})
    edge.submit({"message_id": "bad", "patient_id": "P1", "heart_rate": 135, "spo2": 88, "systolic_bp": 95, "diastolic_bp": 60, "temperature": 38.9})
    assert len(edge.buffer) == 4 and sent == []                      # nothing lost while the network is down
    assert edge.buffer[-1]["edge_critical"] is True                  # the phone's own rule marked it, with no network
    up["ok"] = True
    assert edge.flush() == 4
    return sent


def test_edge_device_keeps_messages_while_the_network_is_down_and_sends_oldest_first():
    assert _fill_edge() == ["n0", "n1", "n2", "bad"]                  # in time order, so the API's alert logic sees them in order


def test_edge_device_can_send_critical_first_the_option_tested_and_rejected_in_notebook_03():
    assert _fill_edge(critical_first=True) == ["bad", "n0", "n1", "n2"]


def test_edge_buffer_has_a_limit_and_drops_ordinary_readings_first():
    edge = EdgeDevice(lambda m: False, buffer_limit=3)
    base = dict(heart_rate=72, spo2=97, systolic_bp=120, temperature=36.7)
    edge.submit({"message_id": "crit", "patient_id": "P1", "heart_rate": 140, "spo2": 85, "systolic_bp": 88, "temperature": 39.5})
    for i in range(5):
        edge.submit({"message_id": f"n{i}", "patient_id": "P1", **base})
    assert len(edge.buffer) == 3 and "crit" in [m["message_id"] for m in edge.buffer] and edge.dropped == 3
