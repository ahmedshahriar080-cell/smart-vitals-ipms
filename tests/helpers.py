"""Shared set-up for the tests: a throw-away API with a few seeded patients and a clock we control."""
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.api import create_app
from app.seed import seed

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)
PASSWORD = "test-password-123"
DEVICE = {"X-Device-Key": "test-device-key"}
NORMAL = dict(heart_rate=72, spo2=97, systolic_bp=120, diastolic_bp=78, temperature=36.7)
CRITICAL = dict(heart_rate=135, spo2=88, systolic_bp=95, diastolic_bp=60, temperature=38.9)


class Rig:
    """A fresh API + database. rig.clock['t'] is 'now'. Patients alternate between dr_khan (P001, P003...) and dr_obi (P002...)."""

    def __init__(self, n_patients=6, **config):
        self.tmp = tempfile.TemporaryDirectory()
        db = os.path.join(self.tmp.name, "test.db")
        seed(db, ROOT / "data" / "sim_patients.csv", password=PASSWORD, n_patients=n_patients)
        self.clock = {"t": T0}
        self.app = create_app({"DATABASE_PATH": db, "SECRET_KEY": "k" * 40, "DEVICE_KEY": "test-device-key",
                               "NOW": lambda: self.clock["t"], **config})
        self.client = self.app.test_client()
        self.n = 0

    def send(self, patient, minute, vitals, message_id=None, arrives_after_s=0, **extra):
        """Send one reading measured `minute` minutes after T0; 'now' becomes measured time + delay."""
        measured = T0 + timedelta(minutes=minute)
        self.clock["t"] = measured + timedelta(seconds=arrives_after_s)
        self.n += 1
        body = {"message_id": message_id or f"{patient}-{minute}-{self.n}", "patient_id": patient,
                "measured_at": measured.isoformat(), **vitals, **extra}
        r = self.client.post("/ingest", json=body, headers=DEVICE)
        return r.get_json(), r.status_code

    def login(self, username, password=PASSWORD):
        r = self.client.post("/auth/login", json={"username": username, "password": password})
        return {"Authorization": "Bearer " + r.get_json()["token"]} if r.status_code == 200 else None

    def warm_up(self, patient, minutes=6):
        for m in range(minutes):
            self.send(patient, m, NORMAL)
