"""Simulated patients and their vital signs. No real patient data is used anywhere.

How a reading is made:
  1. Each patient has a baseline for every vital sign (higher blood pressure with hypertension, glucose for diabetes).
  2. A slow, smooth wander (AR(1) noise) and a gentle daily rhythm are added: the TRUE values.
  3. Deterioration episodes start at random (more often in High-risk patients): respiratory, infection, hypertensive
     crisis, fast or slow heart rhythm, low or high glucose. Each ramps up, holds, and ramps down.
  4. The label (Normal / Warning / Critical) is computed from the TRUE values with the points rule in svitals.labels.
  5. The sensor then reports the true value plus measurement noise (the MEASURED values the model gets), and
     problems are added on purpose: dropouts, delays, glitches, duplicates and frozen sensors.
"""
import numpy as np
import pandas as pd

from svitals.cleaning import clean_frame
from svitals.labels import label_frame
from svitals.risk import risk_level
from svitals.vitals import VITALS

EPISODE_RATE = {1: 0.14, 2: 0.30, 3: 0.55}          # new episodes per patient-hour, by risk level
NOISE_AR = {"heart_rate": 1.0, "spo2": 0.22, "systolic_bp": 1.6, "diastolic_bp": 1.0, "temperature": 0.03, "glucose": 2.5}
SENSOR_SD = {"heart_rate": 2.0, "spo2": 0.7, "systolic_bp": 4.0, "diastolic_bp": 3.0, "temperature": 0.12, "glucose": 6.0}

# peak change in each vital for each episode type: (moderate, severe)
EPISODES = {
    "respiratory": {"spo2": (-5.5, -9.5), "heart_rate": (16, 30), "temperature": (0.2, 0.4)},
    "infection": {"temperature": (1.9, 2.9), "heart_rate": (26, 46), "systolic_bp": (-16, -36), "spo2": (-1.5, -3.5)},
    "hypertensive": {"systolic_bp": (50, 85), "diastolic_bp": (26, 42), "heart_rate": (8, 15)},
    "tachycardia": {"heart_rate": (48, 82), "systolic_bp": (-6, -16)},
    "bradycardia": {"heart_rate": (-27, -37), "systolic_bp": (-12, -28)},
    "hypoglycaemia": {"glucose": (-62, -92), "heart_rate": (10, 18)},
    "hyperglycaemia": {"glucose": (140, 270)},
}

DEFAULT_PROBLEMS = {"dropout_vital": 0.015,       # chance that one vital is missing in a reading
                    "dropout_burst": 0.0015,      # chance per minute that the whole sensor goes quiet...
                    "burst_minutes": (3, 12),     # ...for this many minutes
                    "glitch": 0.004,              # chance per vital of an impossible value
                    "frozen_patients": 0.06,      # share of patients whose sensor freezes once
                    "frozen_minutes": 12,
                    "delay": 0.02,                # share of messages that arrive late (2 to 10 minutes)
                    "duplicate": 0.03}            # share of messages sent more than once (MQTT QoS 1)


def make_patients(n, seed=1):
    rs = np.random.RandomState(seed)
    rows = []
    for i in range(1, n + 1):
        conditions = [c for c, p in [("hypertension", .45), ("diabetes", .35), ("arrhythmia", .20)] if rs.rand() < p]
        age = int(np.clip(rs.normal(62, 14), 25, 90))
        admissions = int(min(rs.poisson(0.6), 2))
        rows.append({"patient_id": f"P{i:03d}", "age": age, "conditions": ",".join(conditions), "admissions": admissions,
                     "risk_level": risk_level(conditions, age, admissions), "diabetic": int("diabetes" in conditions)})
    return pd.DataFrame(rows)


def _trapezoid(n, start, ramp_up, hold, ramp_down):
    s = np.zeros(n)
    t = np.arange(n)
    up = (t >= start) & (t < start + ramp_up)
    s[up] = (t[up] - start) / ramp_up
    flat = (t >= start + ramp_up) & (t < start + ramp_up + hold)
    s[flat] = 1.0
    down = (t >= start + ramp_up + hold) & (t < start + ramp_up + hold + ramp_down)
    s[down] = 1 - (t[down] - start - ramp_up - hold) / ramp_down
    return s


def _true_vitals(patient, minutes, rs):
    """True (noise-free) vital signs for one patient, one value per minute."""
    cond = patient["conditions"].split(",") if patient["conditions"] else []
    hyp, diab, arr = "hypertension" in cond, patient["diabetic"] == 1, "arrhythmia" in cond
    sbp0 = rs.normal(122, 8) + (15 if hyp else 0)
    base = {"heart_rate": rs.normal(70, 7), "spo2": min(rs.normal(97.3, 0.7), 99.3), "systolic_bp": sbp0,
            "diastolic_bp": sbp0 * 0.64 + rs.normal(0, 3), "temperature": rs.normal(36.7, 0.22),
            "glucose": rs.normal(140 if diab else 100, 18 if diab else 8)}
    t = np.arange(minutes)
    out = {}
    for v in VITALS:
        e = np.zeros(minutes)
        for k in range(1, minutes):
            e[k] = 0.96 * e[k - 1] + rs.normal(0, NOISE_AR[v] * (1.6 if (v == "heart_rate" and arr) else 1.0))
        out[v] = base[v] + e
    out["heart_rate"] += 3 * np.sin(2 * np.pi * t / 480)
    out["glucose"] += 10 * np.sin(2 * np.pi * t / 240 + rs.uniform(0, 6))
    # deterioration episodes
    n_ep = rs.poisson(EPISODE_RATE[patient["risk_level"]] * minutes / 60)
    kinds = list(EPISODES)
    weights = np.array([1.0, 1.0, 3.0 if hyp else 0.4, 3.0 if arr else 0.3, 1.5 if arr else 0.2,
                        2.5 if diab else 0.0, 2.0 if diab else 0.0])
    for _ in range(n_ep):
        kind = rs.choice(kinds, p=weights / weights.sum())
        sev = 1 if rs.rand() < 0.5 else 0           # 0 moderate, 1 severe
        shape = _trapezoid(minutes, rs.randint(5, max(6, minutes - 40)), rs.randint(8, 20), rs.randint(15, 50), rs.randint(8, 20))
        for v, effect in EPISODES[kind].items():
            out[v] = out[v] + shape * effect[sev] * rs.uniform(0.9, 1.1)
    out["spo2"] = np.minimum(out["spo2"], 100.0)
    return out


def simulate_cohort(n_patients=120, minutes=600, seed=7, problems=None):
    """One row per patient per minute. Columns: patient_id, minute, risk_level, diabetic, true_* values, true_points,
    status (the label, from the TRUE values), and the measured values (with the problems added)."""
    p = {**DEFAULT_PROBLEMS, **(problems or {})}
    rs = np.random.RandomState(seed)
    patients = make_patients(n_patients, seed + 1000)
    frames = []
    frozen_ids = set(rs.choice(patients["patient_id"], size=int(round(p["frozen_patients"] * n_patients)), replace=False))
    for _, pat in patients.iterrows():
        true = _true_vitals(pat, minutes, rs)
        df = pd.DataFrame({"patient_id": pat["patient_id"], "minute": np.arange(minutes),
                           "risk_level": pat["risk_level"], "diabetic": pat["diabetic"]})
        for v in VITALS:
            df["true_" + v] = true[v]
        tv = df[["true_" + v for v in VITALS]].rename(columns=lambda c: c[5:])
        tv["diabetic"] = df["diabetic"]
        df["true_points"], df["status"] = label_frame(tv)
        for v in VITALS:                                      # what the sensor reports
            m = true[v] + rs.normal(0, SENSOR_SD[v], minutes)
            df[v] = np.round(m, 1 if v == "temperature" else 0)
        df["spo2"] = df["spo2"].clip(upper=100)
        for v in VITALS:                                      # problems: one missing value, impossible value
            df.loc[rs.rand(minutes) < p["dropout_vital"], v] = np.nan
            g = rs.rand(minutes) < p["glitch"]
            df.loc[g, v] = rs.choice([0.0, 250.0, 999.0, -1.0], size=int(g.sum()))
        k = 0                                                 # the whole sensor goes quiet for a few minutes
        while k < minutes:
            if rs.rand() < p["dropout_burst"]:
                length = rs.randint(*p["burst_minutes"])
                df.loc[k:k + length, VITALS] = np.nan
                k += length
            k += 1
        if pat["patient_id"] in frozen_ids:                   # the sensor repeats one reading
            hi = max(2, minutes - p["frozen_minutes"] - 1)
            s = rs.randint(min(60, hi - 1), hi)
            for v in VITALS:
                df.loc[s:s + p["frozen_minutes"], v] = df.loc[s, v]
        frames.append(df)
    cohort = pd.concat(frames, ignore_index=True)
    cohort.attrs["patients"] = patients
    return cohort


def to_training_frame(cohort):
    """What the model gets: the measured values with impossible ones removed (the same cleaning as the API), plus window
    features. Rows where the whole sensor was quiet (fewer than 3 of the 4 core vitals) are kept out: the live system
    classifies those as 'No data', it does not guess."""
    from svitals.features import add_window_features
    from svitals.vitals import CORE
    df = clean_frame(cohort[["patient_id", "minute", "risk_level", "diabetic"] + VITALS + ["status"]])
    df = add_window_features(df, order_col="minute")
    df["usable"] = df[CORE].notna().sum(axis=1) >= 3
    return df


def to_messages(cohort, start, seed=3, problems=None):
    """Turn a cohort into the messages a feed would send: ISO timestamps, message ids, late arrivals and duplicates.
    Returns a list of dicts sorted by arrival time. `start` is the time of minute 0 (a datetime, UTC)."""
    from datetime import timedelta
    p = {**DEFAULT_PROBLEMS, **(problems or {})}
    rs = np.random.RandomState(seed)
    out = []
    for r in cohort.itertuples(index=False):
        measured = start + timedelta(minutes=int(r.minute))
        msg = {"message_id": f"{r.patient_id}-{int(r.minute):05d}", "patient_id": r.patient_id,
               "measured_at": measured.isoformat()}
        for v in VITALS:
            x = getattr(r, v)
            msg[v] = None if x != x else float(x)
        delay = rs.randint(120, 600) if rs.rand() < p["delay"] else 0
        msg["_arrives"] = measured + timedelta(seconds=int(delay))
        out.append(msg)
        if rs.rand() < p["duplicate"]:
            for _ in range(rs.randint(1, 3)):
                dup = dict(msg)
                dup["_arrives"] = msg["_arrives"] + timedelta(seconds=int(rs.randint(1, 20)))
                out.append(dup)
    out.sort(key=lambda m: m["_arrives"])
    return out
