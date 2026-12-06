"""Live-demo helper: makes the two moments of the demo happen on cue, through the real API, like a patient's phone would.

The system must be running (docker compose up -d). In a second terminal:

  python -m tools.demo critical          P005 gets 2 Critical readings: an alert, a pop-up on the Ward Overview
  python -m tools.demo critical P006     the same for another patient
  python -m tools.demo dropout           P006's SpO2 sensor goes silent for one reading: no false alert
  python -m tools.demo dropout P003      the same for another patient

The readings go through POST /ingest with the device key from .env, exactly like the simulator's: the model, the
alert rule, the notifications and the audit trail all work as normal. Nothing is changed by hand in the database.
In the demo ward dr_khan looks after every patient except P002 (dr_obi's), so the demo shows on his Ward Overview.
The readings are simulated, like every reading in this project: no real patient data.
"""
import argparse
import json
import os
import sys
import uuid
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Clearly Critical on the NEWS2-inspired rule: fast pulse, low oxygen, low blood pressure, fever
CRITICAL = {"heart_rate": 132, "spo2": 88, "systolic_bp": 92, "diastolic_bp": 58, "temperature": 39.2}
# Ordinary readings, except that the SpO2 sensor sends nothing
DROPOUT = {"heart_rate": 76, "spo2": None, "systolic_bp": 122, "diastolic_bp": 78, "temperature": 36.8}


def device_key():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DEVICE_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    key = os.environ.get("DEVICE_KEY")
    if not key:
        sys.exit("No DEVICE_KEY found in .env. Is this the project folder?")
    return key


def send(api, key, patient, vitals, seconds_ago=0):
    """Send one reading to the API, as the patient's phone would. Returns the API's answer."""
    body = {"message_id": "demo-" + uuid.uuid4().hex, "patient_id": patient,
            "measured_at": (datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)).isoformat(), **vitals}
    req = urllib.request.Request(api.rstrip("/") + "/ingest", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "X-Device-Key": key})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error", "")
        except ValueError:
            msg = ""
        sys.exit(f"The API refused the reading ({e.code} {msg}). Check the patient ID and DEVICE_KEY in .env.")
    except urllib.error.URLError:
        sys.exit(f"Cannot reach the API at {api}. Is the system running? (docker compose up -d)")


def critical(api, key, patient):
    """Up to 3 Critical readings a few seconds apart: the alert rule needs 2 in a row (ADR 3)."""
    answers = [send(api, key, patient, CRITICAL, seconds_ago=s) for s in (4, 2, 0)]
    alert = next((a["alert_id"] for a in answers if a.get("alert_id")), None)
    return {"patient": patient, "statuses": [a.get("status") for a in answers], "alert_id": alert}


def dropout(api, key, patient):
    a = send(api, key, patient, DROPOUT)
    return {"patient": patient, "status": a.get("status"), "flags": a.get("flags", []), "alert_id": a.get("alert_id")}


def main(argv=None):
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description="Make the live demo's moments happen on cue.")
    ap.add_argument("what", choices=["critical", "dropout"], help="critical: a patient deteriorates; dropout: one sensor goes silent")
    ap.add_argument("patient", nargs="?", help="patient ID (default P005 for critical, P006 for dropout)")
    ap.add_argument("--api", default="http://localhost:5000", help="the API's address")
    args = ap.parse_args(argv)
    key, pid = device_key(), (args.patient or ("P005" if args.what == "critical" else "P006")).upper()

    if args.what == "critical":
        r = critical(args.api, key, pid)
        print(f"{pid}: 3 Critical readings sent (heart rate 132, SpO2 88, BP 92/58, temperature 39.2).")
        print(f"  The model said: {', '.join(s or 'rejected' for s in r['statuses'])}")
        if r["alert_id"]:
            print(f"  Alert {r['alert_id']} raised and dr_khan notified.")
            print("  On the Ward Overview, within 5 seconds: a pop-up, a red dot on the patient's button, and the alert in Open alerts with Acknowledge.")
        else:
            print(f"  No new alert: {pid} already has an alert episode open (one alert per episode, ADR 3).")
            other = "P003" if pid == "P006" else "P006"
            print(f"  Acknowledge {pid}'s alert on the Ward Overview, or use another patient:  python -m tools.demo critical {other}")
    else:
        r = dropout(args.api, key, pid)
        print(f"{pid}: 1 reading sent with the SpO2 sensor silent (heart rate 76, BP 122/78, temperature 36.8).")
        shown = [f for f in r["flags"] if not f.startswith("ignored:")]
        print(f"  The model said: {r['status'] or 'rejected'}   flags: {', '.join(shown) or 'none'}")
        print("  " + ("No false alert." if not r["alert_id"] else f"Alert {r['alert_id']} raised: check this before the demo."))
        print(f"  Click {pid}, then 'Full record and history': the reading is at the top of 'Sensor problems handled', and there is no alert.")
        print("  (The SpO2 tile shows 'missing now' only until the next reading arrives, about 5 seconds later.)")


if __name__ == "__main__":
    main()
