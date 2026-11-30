"""Model inputs: the cleaned vitals plus a short memory of the last few readings (a sequence of readings, per the brief).
The same function builds the features for training and for the live API, so they cannot drift apart."""
import numpy as np
import pandas as pd

from .vitals import VITALS

WINDOW = 5
FEATURES = VITALS + ["risk_level", "diabetic", "hr_mean5", "spo2_min5", "sbp_mean5", "temp_mean5", "spo2_delta", "hr_delta"]


def add_window_features(df, patient_col="patient_id", order_col="measured_at"):
    """Adds rolling features per patient, using only the current and earlier readings (never the future).
    NaN (a dropout or glitch) is skipped inside each window."""
    df = df.sort_values([patient_col, order_col], kind="stable").copy()
    g = df.groupby(patient_col, sort=False)
    roll = lambda col, fn: g[col].transform(lambda s: getattr(s.rolling(WINDOW, min_periods=1), fn)())
    df["hr_mean5"] = roll("heart_rate", "mean")
    df["spo2_min5"] = roll("spo2", "min")
    df["sbp_mean5"] = roll("systolic_bp", "mean")
    df["temp_mean5"] = roll("temperature", "mean")
    df["spo2_delta"] = g["spo2"].diff().fillna(0.0)
    df["hr_delta"] = g["heart_rate"].diff().fillna(0.0)
    return df


def drop_vital(frame, vital, patient_col="patient_id", order_col="minute"):
    """The same readings as if `vital`'s sensor sent nothing the whole time: the value is missing and the window
    features are rebuilt without it, exactly as the live API would see them."""
    out = frame.copy()
    out[vital] = np.nan
    out = add_window_features(out, patient_col=patient_col, order_col=order_col)
    return out.loc[frame.index]


def row_features(history_rows, new_row, patient_info):
    """Features for one new reading in the live system.
    history_rows: the patient's last few stored readings before this one (dicts of cleaned vitals, oldest first)."""
    rows = [dict(r) for r in history_rows[-(WINDOW - 1):]] + [dict(new_row)]
    frame = pd.DataFrame(rows)
    for v in VITALS:
        if v not in frame:
            frame[v] = np.nan
    frame["patient_id"] = "x"
    frame["measured_at"] = np.arange(len(frame))
    frame["risk_level"] = patient_info["risk_level"]
    frame["diabetic"] = int(patient_info["diabetic"])
    out = add_window_features(frame)
    return out.iloc[[-1]][FEATURES].astype(float).reset_index(drop=True)
