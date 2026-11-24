"""The vital signs the system monitors, and the limits of what a real sensor can report."""
import math

VITALS = ["heart_rate", "spo2", "systolic_bp", "diastolic_bp", "temperature", "glucose"]
CORE = ["heart_rate", "spo2", "systolic_bp", "temperature"]      # a reading needs at least 3 of these to be classified
UNITS = {"heart_rate": "bpm", "spo2": "%", "systolic_bp": "mmHg", "diastolic_bp": "mmHg",
         "temperature": "°C", "glucose": "mg/dL"}
NAMES = {"heart_rate": "Heart rate", "spo2": "SpO2", "systolic_bp": "Systolic BP", "diastolic_bp": "Diastolic BP",
         "temperature": "Temperature", "glucose": "Glucose"}

# Values outside these limits cannot come from a living patient: they are sensor errors (glitches), not Critical readings.
PLAUSIBLE = {"heart_rate": (20, 220), "spo2": (50, 100), "systolic_bp": (50, 260), "diastolic_bp": (30, 160),
             "temperature": (30.0, 43.0), "glucose": (20, 600)}

RISK_NAMES = {1: "Low", 2: "Medium", 3: "High"}
STATUSES = ["Normal", "Warning", "Critical"]


def is_missing(value):
    """True for None, NaN or anything that is not a number."""
    if value is None or isinstance(value, bool):
        return True
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return True
