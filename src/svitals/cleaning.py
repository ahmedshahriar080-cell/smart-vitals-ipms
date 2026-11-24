"""R9: turn a raw message into a cleaned reading, and say what was wrong with it.

Missing values and impossible values (sensor glitches) both become NaN, with a flag, so the model never sees them
as real measurements and a glitch can never raise a Critical alert."""
from datetime import datetime, timezone

from .vitals import VITALS, CORE, PLAUSIBLE, is_missing

DELAY_LIMIT_S = 120          # a message that arrives more than 2 minutes after it was measured counts as delayed
MIN_CORE_VALID = 3           # at least 3 of heart rate, SpO2, systolic BP, temperature are needed to classify


def clean_vitals(raw, diabetic=False):
    """Returns (clean values with NaN for bad ones, list of flags, number of valid core vitals)."""
    clean, flags = {}, []
    for name in VITALS:
        v = raw.get(name)
        if name == "glucose" and not diabetic:
            clean[name] = float("nan")             # not monitored for this patient: not a gap
            if not is_missing(v):
                flags.append("ignored:glucose")
            continue
        if is_missing(v):
            clean[name] = float("nan")
            flags.append(f"missing:{name}")
            continue
        v = float(v)
        lo, hi = PLAUSIBLE[name]
        if v < lo or v > hi:
            clean[name] = float("nan")
            flags.append(f"glitch:{name}")
        else:
            clean[name] = v
    valid_core = sum(1 for n in CORE if clean[n] == clean[n])
    return clean, flags, valid_core


def is_usable(valid_core):
    return valid_core >= MIN_CORE_VALID


def parse_time(text):
    """ISO 8601 text to an aware UTC datetime. Raises ValueError for anything else."""
    if not isinstance(text, str):
        raise ValueError("time must be text in ISO 8601 format")
    t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def delay_seconds(measured_at, received_at):
    return (received_at - measured_at).total_seconds()


def is_frozen(history, new, n=10):
    """True when the last n readings (history + new) are all identical in every vital: a stuck sensor (Week 6).
    history and new are lists/dicts of vitals values in time order."""
    rows = [tuple(h) for h in history][-(n - 1):] + [tuple(new)]
    return len(rows) >= n and len(set(rows)) == 1


def clean_frame(df):
    """Vectorised clean_vitals for a whole table: impossible values become NaN. Returns a copy.
    (Glucose of a patient without diabetes is set to NaN.)"""
    import numpy as np
    out = df.copy()
    for name, (lo, hi) in PLAUSIBLE.items():
        if name in out:
            col = out[name].astype(float)
            out[name] = col.where((col >= lo) & (col <= hi))
    if "glucose" in out and "diabetic" in out:
        out.loc[~out["diabetic"].astype(bool), "glucose"] = np.nan
    return out
