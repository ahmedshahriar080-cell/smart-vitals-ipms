"""R1 (risk groups) and the points rule that makes the labels."""
import numpy as np
import pandas as pd

from svitals.labels import label_frame, score_reading, status_from_points, vital_points
from svitals.risk import risk_level, risk_points


def test_r1_risk_groups_follow_conditions_and_history():
    assert risk_level([], 40, 0) == 1                                    # no conditions: Low
    assert risk_level(["hypertension"], 50, 0) == 1                      # 1 point: Low
    assert risk_level(["hypertension", "diabetes"], 50, 0) == 2          # 2 points: Medium
    assert risk_level(["arrhythmia"], 70, 0) == 2                        # 2 + 1 (age) = 3: Medium
    assert risk_level(["arrhythmia", "diabetes"], 70, 1) == 3            # 2+1+1+1 = 5: High
    assert risk_level(["diabetes"], 40, 5) == 2                          # admissions count at most 2: 1 + 2 = 3


def test_r1_every_patient_gets_exactly_one_of_three_groups():
    for conditions in ([], ["hypertension"], ["diabetes", "arrhythmia", "hypertension"]):
        for age in (30, 65, 90):
            for admissions in (0, 1, 3):
                assert risk_level(conditions, age, admissions) in (1, 2, 3)
    assert risk_points(["Hypertension"], 30, 0) == 1                      # not case sensitive


def test_news2_style_bands_for_each_vital():
    assert vital_points("spo2", 91) == 3 and vital_points("spo2", 93) == 2 and vital_points("spo2", 95) == 1 and vital_points("spo2", 97) == 0
    assert vital_points("heart_rate", 40) == 3 and vital_points("heart_rate", 72) == 0 and vital_points("heart_rate", 120) == 2
    assert vital_points("systolic_bp", 85) == 3 and vital_points("systolic_bp", 120) == 0 and vital_points("systolic_bp", 230) == 3
    assert vital_points("temperature", 34.9) == 3 and vital_points("temperature", 37.0) == 0 and vital_points("temperature", 39.5) == 2
    assert vital_points("glucose", 50, diabetic=True) == 3 and vital_points("glucose", 50, diabetic=False) == 0
    assert vital_points("heart_rate", float("nan")) == 0                  # unknown counts as 0


def test_status_rule():
    assert str(status_from_points(0, 0)) == "Normal"
    assert str(status_from_points(3, 2)) == "Warning"
    assert str(status_from_points(3, 3)) == "Warning"                     # a single 3 is at least a Warning
    assert str(status_from_points(5, 3)) == "Critical"
    assert str(status_from_points(7, 2)) == "Critical"


def test_score_reading_example():
    s = score_reading({"heart_rate": 135, "spo2": 88, "systolic_bp": 95, "temperature": 38.9, "diastolic_bp": 60}, False)
    assert s["total"] == 9 and s["status"] == "Critical"
    assert score_reading({"heart_rate": 72, "spo2": 98, "systolic_bp": 120, "temperature": 36.8}, False)["status"] == "Normal"


def test_vectorised_labels_match_one_at_a_time():
    rs = np.random.RandomState(0)
    df = pd.DataFrame({"heart_rate": rs.uniform(30, 160, 300), "spo2": rs.uniform(80, 100, 300), "systolic_bp": rs.uniform(70, 240, 300),
                       "diastolic_bp": rs.uniform(40, 120, 300), "temperature": rs.uniform(34, 40, 300),
                       "glucose": rs.uniform(40, 450, 300), "diabetic": rs.randint(0, 2, 300)})
    _, status = label_frame(df)
    for i in range(300):
        assert score_reading(df.iloc[i].to_dict(), bool(df.diabetic.iloc[i]))["status"] == status[i]
