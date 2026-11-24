"""The points rule that labels each reading Normal, Warning or Critical.

It is modelled on the National Early Warning Score 2 (Royal College of Physicians, 2017) but it is NOT NEWS2 and
it is NOT a clinical score. Differences: no respiratory rate, consciousness or supplemental oxygen; SpO2 scale 1
only; diastolic blood pressure and glucose (diabetic patients only) are added with points I chose myself; and the
Normal / Warning / Critical cut-offs are my own. Heart rate, SpO2, systolic blood pressure and temperature use
the NEWS2 bands.
"""
import numpy as np

from .vitals import VITALS, is_missing


def _points(x, conditions):
    """conditions: list of (boolean array, points); the first true condition wins; default 0."""
    return np.select([c for c, _ in conditions], [p for _, p in conditions], default=0)


def vital_points(name, x, diabetic=True):
    """Points (0 to 3) for one vital sign. x may be a number or an array. NaN gives 0 (unknown)."""
    x = np.asarray(x, dtype=float)
    if name == "spo2":
        pts = _points(x, [(x < 92, 3), (x < 94, 2), (x < 96, 1)])
    elif name == "heart_rate":
        pts = _points(x, [(x < 41, 3), (x < 51, 1), (x < 91, 0), (x < 111, 1), (x < 131, 2), (x >= 131, 3)])
    elif name == "systolic_bp":
        pts = _points(x, [(x < 91, 3), (x < 101, 2), (x < 111, 1), (x < 220, 0), (x >= 220, 3)])
    elif name == "temperature":
        pts = _points(x, [(x <= 35.0, 3), (x <= 36.0, 1), (x <= 38.0, 0), (x <= 39.0, 1), (x > 39.0, 2)])
    elif name == "diastolic_bp":                       # own bands, not NEWS2
        pts = _points(x, [(x <= 50, 2), (x < 100, 0), (x < 110, 1), (x >= 110, 2)])
    elif name == "glucose":                            # own bands, not NEWS2; only scored for patients with diabetes
        pts = _points(x, [(x < 54, 3), (x < 70, 2), (x <= 180, 0), (x <= 250, 1), (x <= 400, 2), (x > 400, 3)])
        pts = np.where(np.asarray(diabetic, dtype=bool), pts, 0)
    else:
        raise KeyError(name)
    return np.where(np.isnan(x), 0, pts)


def status_from_points(total, max_single):
    """Critical: 7 or more points, or a single vital worth 3 points together with 5 or more in total.
    Warning: 3 or more points, or any single vital worth 3 points. Otherwise Normal."""
    total = np.asarray(total)
    max_single = np.asarray(max_single)
    critical = (total >= 7) | ((max_single >= 3) & (total >= 5))
    warning = (total >= 3) | (max_single >= 3)
    return np.where(critical, "Critical", np.where(warning, "Warning", "Normal"))


def score_reading(vitals, diabetic=False):
    """Score one reading (a dict). Returns total points, the points per vital, and the status."""
    per = {}
    for name in VITALS:
        v = vitals.get(name)
        per[name] = 0 if is_missing(v) else int(vital_points(name, float(v), diabetic))
    total, top = sum(per.values()), max(per.values())
    return {"total": total, "per_vital": per, "max_single": top, "status": str(status_from_points(total, top))}


def label_frame(df):
    """Vectorised version for a whole table (columns = the vital names, plus 'diabetic'). Returns (points, status)."""
    diabetic = df["diabetic"].astype(bool).values
    cols = [vital_points(v, df[v].values, diabetic) for v in VITALS if v in df.columns]
    stack = np.vstack(cols)
    total, top = stack.sum(axis=0), stack.max(axis=0)
    return total, status_from_points(total, top)
