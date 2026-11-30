"""R9 and ADR 4: a sensor that stops working for a long time must not flood the clinician with false alarms."""
import numpy as np

from svitals.features import FEATURES, drop_vital
from svitals.model_io import load_model
from svitals.training import (DROPOUT_VITALS, load_training_frame, patient_split, predict_with_threshold, scores,
                              with_sensor_dropouts)
from tests.helpers import ROOT


def test_drop_vital_removes_the_value_and_its_window_feature():
    df = load_training_frame(ROOT / "data" / "sim_vitals.csv")
    sample = df[df["patient_id"].isin(df["patient_id"].unique()[:3])]
    out = drop_vital(sample, "spo2")
    assert out["spo2"].isna().all() and out["spo2_min5"].isna().all()
    assert (out["heart_rate"].fillna(-1) == sample["heart_rate"].fillna(-1)).all()       # other vitals untouched
    assert (out.index == sample.index).all() and (out["status"] == sample["status"]).all()


def test_dropout_copies_keep_the_label_and_the_patient():
    df = load_training_frame(ROOT / "data" / "sim_vitals.csv")
    learn, _ = patient_split(df)
    aug = with_sensor_dropouts(df.iloc[learn])
    copies = aug[aug["patient_id"].str.contains("_no_")]
    assert len(aug) > len(learn) and set(copies["patient_id"].str.split("_no_").str[1]) == set(DROPOUT_VITALS)
    for v in DROPOUT_VITALS:
        assert copies.loc[copies["patient_id"].str.endswith(f"_no_{v}"), v].isna().all()
    assert (copies["source_patient"] == copies["patient_id"].str.split("_no_").str[0]).all()


def test_a_dead_sensor_does_not_flood_the_clinician_with_false_alarms():
    model, info = load_model(ROOT / "models" / "model.joblib")
    df = load_training_frame(ROOT / "data" / "sim_vitals.csv")
    _, test = patient_split(df)
    t = df.iloc[test]
    for v in DROPOUT_VITALS:
        pred = predict_with_threshold(model, drop_vital(t, v)[FEATURES], info["critical_threshold"])[0]
        s = scores(t["status"], pred)
        assert s["false alarms per 100 Normal"] < 5, f"{v} dead: {s['false alarms per 100 Normal']:.1f} false alarms per 100 Normal"
        assert s["recall: Critical"] >= 0.90, f"{v} dead: recall {s['recall: Critical']:.3f}"
