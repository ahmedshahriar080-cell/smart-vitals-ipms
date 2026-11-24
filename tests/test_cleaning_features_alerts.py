"""R9 building blocks: cleaning, duplicates, window features and the alert policy."""
import numpy as np
import pandas as pd

from svitals.alerts import AlertPolicy, new_state, update_alert_state
from svitals.cleaning import clean_frame, clean_vitals, is_frozen, is_usable
from svitals.features import FEATURES, add_window_features, row_features
from svitals.vitals import VITALS


def test_impossible_values_become_missing_with_a_flag():
    clean, flags, valid = clean_vitals({"heart_rate": 250, "spo2": 0, "systolic_bp": 120, "temperature": 36.8, "diastolic_bp": 80}, False)
    assert np.isnan(clean["heart_rate"]) and np.isnan(clean["spo2"])
    assert "glitch:heart_rate" in flags and "glitch:spo2" in flags
    assert valid == 2 and not is_usable(valid)


def test_missing_values_are_flagged_not_guessed():
    clean, flags, valid = clean_vitals({"heart_rate": 70, "systolic_bp": 120, "temperature": 36.8}, False)
    assert "missing:spo2" in flags and valid == 3 and is_usable(valid)


def test_glucose_is_only_monitored_for_diabetes():
    clean, flags, _ = clean_vitals({"heart_rate": 70, "spo2": 97, "systolic_bp": 120, "temperature": 36.8, "glucose": 140}, False)
    assert np.isnan(clean["glucose"]) and "missing:glucose" not in flags
    clean, _, _ = clean_vitals({"heart_rate": 70, "spo2": 97, "systolic_bp": 120, "temperature": 36.8, "glucose": 140}, True)
    assert clean["glucose"] == 140


def test_text_and_booleans_are_not_numbers():
    clean, flags, _ = clean_vitals({"heart_rate": "fast", "spo2": True, "systolic_bp": 120, "temperature": 36.8}, False)
    assert np.isnan(clean["heart_rate"]) and np.isnan(clean["spo2"])


def test_clean_frame_agrees_with_clean_vitals():
    rs = np.random.RandomState(1)
    df = pd.DataFrame({v: rs.uniform(-10, 400, 200) for v in VITALS})
    df["diabetic"] = rs.randint(0, 2, 200)
    cleaned = clean_frame(df)
    for i in range(0, 200, 7):
        one, _, _ = clean_vitals({v: df[v].iloc[i] for v in VITALS}, bool(df.diabetic.iloc[i]))
        for v in VITALS:
            assert (np.isnan(one[v]) and np.isnan(cleaned[v].iloc[i])) or one[v] == cleaned[v].iloc[i]


def test_frozen_sensor_needs_ten_identical_readings():
    same = (72, 97, 120, 78, 36.7, None)
    assert not is_frozen([same] * 8, same)
    assert is_frozen([same] * 9, same)
    assert not is_frozen([same] * 8 + [(73, 97, 120, 78, 36.7, None)], same)


def test_window_features_use_only_past_readings():
    df = pd.DataFrame({"patient_id": ["a"] * 4, "measured_at": range(4), "heart_rate": [60.0, 70, 80, 90],
                       "spo2": [98.0, 97, 96, 95], "systolic_bp": 120.0, "temperature": 36.5})
    out = add_window_features(df)
    assert out["hr_mean5"].tolist() == [60, 65, 70, 75]                  # mean of the readings so far, never the future
    assert out["spo2_delta"].tolist()[1:] == [-1, -1, -1]


def test_live_features_equal_training_features():
    """The API builds features from the last stored readings: they must equal the training-time features."""
    rs = np.random.RandomState(5)
    df = pd.DataFrame({v: rs.uniform(60, 130, 8) for v in VITALS})
    df["spo2"] = rs.uniform(90, 99, 8)
    df.loc[3, "heart_rate"] = np.nan
    df["patient_id"], df["measured_at"], df["risk_level"], df["diabetic"] = "a", range(8), 2, 1
    full = add_window_features(df)
    hist = df.iloc[:7][VITALS].to_dict("records")
    live = row_features(hist, df.iloc[7][VITALS].to_dict(), {"risk_level": 2, "diabetic": 1})
    for f in FEATURES:
        a, b = full.iloc[7][f], live.iloc[0][f]
        assert (np.isnan(a) and np.isnan(b)) or abs(a - b) < 1e-9, f


def test_alert_needs_two_critical_readings_in_a_row():
    s = new_state()
    s, fire = update_alert_state(s, "Critical", 0.6)
    assert not fire
    s, fire = update_alert_state(s, "Critical", 0.6)
    assert fire


def test_one_very_sure_reading_alerts_at_once():
    s, fire = update_alert_state(new_state(), "Critical", 0.97)
    assert fire


def test_one_alert_per_episode_then_it_resets():
    s, alerts = new_state(), 0
    for _ in range(30):                                                  # 30 Critical minutes in a row: one alert
        s, fire = update_alert_state(s, "Critical", 0.95)
        alerts += fire
    assert alerts == 1
    for _ in range(10):                                                  # 10 non-Critical readings close the episode
        s, fire = update_alert_state(s, "Normal", 0.01)
    s, fire = update_alert_state(s, "Critical", 0.95)
    assert fire


def test_a_single_glitchy_critical_between_normals_is_not_an_alert():
    s, alerts = new_state(), 0
    for status, p in [("Normal", .0), ("Critical", .6), ("Normal", .0), ("Critical", .6), ("Normal", .0)]:
        s, fire = update_alert_state(s, status, p)
        alerts += fire
    assert alerts == 0


def test_confirm_n_can_be_changed():
    s = new_state()
    for i in range(2):
        s, fire = update_alert_state(s, "Critical", 0.5, AlertPolicy(confirm_n=3))
        assert not fire
    s, fire = update_alert_state(s, "Critical", 0.5, AlertPolicy(confirm_n=3))
    assert fire
