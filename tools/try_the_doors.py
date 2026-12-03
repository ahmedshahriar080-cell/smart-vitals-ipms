"""Try the doors (R5, R7, Output 4): knock on every door of the API and the dashboard as the WRONG person, and check
that each one stays shut. Then check that the right people can still get in, and that refusals are logged.

It builds its own throw-away system (temporary database, made-up keys), so it never touches your real data and
needs nothing running.  Run:  python -m tools.try_the_doors        Writes docs/results/try_the_doors.md."""
import logging
import os
import re
import sys
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from werkzeug.serving import make_server

from app.api import create_app
from app.security import make_token
from app.seed import seed
from dashboard.app import create_app as create_dashboard

ROOT = Path(__file__).resolve().parents[1]
PASSWORD, SECRET, DEVICE_KEY = "doors-test-password", "s" * 40, "doors-device-key"
NORMAL = dict(heart_rate=72, spo2=97, systolic_bp=120, diastolic_bp=78, temperature=36.7)
CRITICAL = dict(heart_rate=135, spo2=88, systolic_bp=95, diastolic_bp=60, temperature=38.9)


class System:
    """A fresh API and dashboard with 6 patients: dr_khan has P001, P003, P005; dr_obi has P002, P004, P006."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        db = os.path.join(self.tmp.name, "doors.db")
        seed(db, ROOT / "data" / "sim_patients.csv", password=PASSWORD, n_patients=6)
        self.app = create_app({"DATABASE_PATH": db, "SECRET_KEY": SECRET, "DEVICE_KEY": DEVICE_KEY})
        self.api = self.app.test_client()
        start = datetime.now(timezone.utc) - timedelta(minutes=20)
        for pid in ("P001", "P002"):                               # a short history, then a Critical episode for P002
            for m in range(8):
                self.reading(pid, start + timedelta(minutes=m), NORMAL)
        for m in (8, 9):
            self.reading("P002", start + timedelta(minutes=m), CRITICAL)
        self.server = make_server("127.0.0.1", 0, self.app, threaded=True)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.dash = create_dashboard({"API_URL": f"http://127.0.0.1:{self.server.server_port}", "SECRET_KEY": "d" * 40}).test_client()

    def reading(self, pid, at, vitals, key=DEVICE_KEY, headers=None):
        body = {"message_id": f"{pid}-{at.isoformat()}", "patient_id": pid, "measured_at": at.isoformat(), **vitals}
        return self.api.post("/ingest", json=body, headers=headers if headers is not None else {"X-Device-Key": key})

    def token(self, username, password=PASSWORD):
        r = self.api.post("/auth/login", json={"username": username, "password": password})
        return r.get_json()["token"] if r.status_code == 200 else None

    def as_user(self, username):
        return {"Authorization": "Bearer " + self.token(username)}

    def dashboard_login(self, username):
        page = self.dash.get("/login").get_data(as_text=True)
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', page).group(1)
        self.dash.post("/login", data={"username": username, "password": PASSWORD, "csrf": csrf})

    def stop(self):
        self.server.shutdown()
        self.tmp.cleanup()


def run():
    logging.getLogger("werkzeug").setLevel(logging.ERROR)          # keep the output readable
    logging.getLogger("app.api").setLevel(logging.ERROR)            # the alert messages of the set-up readings
    s = System()
    now = datetime.now(timezone.utc)
    khan, obi_patient_alert = s.as_user("dr_khan"), None
    patient, admin = s.as_user("patient_p001"), s.as_user("admin")
    with s.app.app_context():
        from app.api import conn
        obi_patient_alert = conn().execute("SELECT id FROM alerts WHERE patient_id = 'P002'").fetchone()[0]
        khan_user = dict(conn().execute("SELECT * FROM users WHERE username = 'dr_khan'").fetchone())
    forged = {"Authorization": "Bearer " + make_token(khan_user, "a-different-secret-" + "x" * 30)}
    expired = {"Authorization": "Bearer " + make_token(khan_user, SECRET, minutes=-1)}
    unsigned = {"Authorization": "Bearer " + jwt.encode({"sub": str(khan_user["id"]), "role": "admin"}, None, algorithm="none")}
    good_limits = {"spo2": {"crit_low": 90, "warn_low": 93}}
    bad_limits = {"spo2": {"crit_low": 95, "warn_low": 90}}

    doors = []                    # (group, door, who knocks, expected status, actual status)

    def knock(group, door, who, expected, response):
        doors.append((group, door, who, expected, response.status_code))

    g = "Device feed (/ingest)"
    knock(g, "Send a reading with no device key", "anyone", 401, s.reading("P001", now, NORMAL, headers={}))
    knock(g, "Send a reading with the wrong device key", "anyone", 401, s.reading("P001", now, NORMAL, key="guess"))
    knock(g, "Send a reading with a clinician's login token instead of the device key", "dr_khan", 401,
          s.reading("P001", now, NORMAL, headers=khan))
    knock(g, "Send a reading for a patient that does not exist", "a real device", 404, s.reading("P999", now, NORMAL))

    g = "Login and tokens"
    knock(g, "Log in with the wrong password", "anyone", 401, s.api.post("/auth/login", json={"username": "dr_obi", "password": "wrong"}))
    for _ in range(4):
        s.api.post("/auth/login", json={"username": "dr_obi", "password": "wrong"})
    knock(g, "Log in with the RIGHT password after 5 wrong ones (account locked)", "anyone", 429,
          s.api.post("/auth/login", json={"username": "dr_obi", "password": PASSWORD}))
    knock(g, "List patients with no token", "anyone", 401, s.api.get("/patients"))
    knock(g, "Open the live monitor data with no token", "anyone", 401, s.api.get("/monitor"))
    knock(g, "List patients with a token signed with a different secret (forged)", "an attacker", 401, s.api.get("/patients", headers=forged))
    knock(g, "List patients with an expired token", "dr_khan", 401, s.api.get("/patients", headers=expired))
    knock(g, "Use an unsigned token that claims to be admin (alg: none)", "an attacker", 401, s.api.get("/admin/audit", headers=unsigned))

    g = "A clinician and another clinician's patient"
    knock(g, "Read P002's readings (dr_obi's patient)", "dr_khan", 403, s.api.get("/patients/P002/readings", headers=khan))
    knock(g, "Read P002's alerts", "dr_khan", 403, s.api.get("/patients/P002/alerts", headers=khan))
    knock(g, "Read P002's alert limits", "dr_khan", 403, s.api.get("/patients/P002/thresholds", headers=khan))
    knock(g, "Change P002's alert limits", "dr_khan", 403, s.api.put("/patients/P002/thresholds", json=good_limits, headers=khan))
    knock(g, "Acknowledge P002's alert", "dr_khan", 403, s.api.post(f"/alerts/{obi_patient_alert}/ack", headers=khan))
    knock(g, "Open the audit log", "dr_khan", 403, s.api.get("/admin/audit", headers=khan))
    knock(g, "Delete old data (purge)", "dr_khan", 403, s.api.post("/admin/purge", json={"days": 1}, headers=khan))

    g = "The patient role"
    knock(g, "Read another patient's readings (P003)", "patient_p001", 403, s.api.get("/patients/P003/readings", headers=patient))
    knock(g, "Change their own alert limits", "patient_p001", 403, s.api.put("/patients/P001/thresholds", json=good_limits, headers=patient))
    knock(g, "List the clinicians' alerts", "patient_p001", 403, s.api.get("/alerts", headers=patient))
    knock(g, "Open the audit log", "patient_p001", 403, s.api.get("/admin/audit", headers=patient))
    knock(g, "Open the live monitor", "patient_p001", 403, s.api.get("/monitor", headers=patient))
    knock(g, "Read the clinicians' notifications", "patient_p001", 403, s.api.get("/notifications", headers=patient))

    g = "Bad input"
    knock(g, "Save alert limits in the wrong order", "dr_khan", 400, s.api.put("/patients/P001/thresholds", json=bad_limits, headers=khan))
    knock(g, "Ask for a patient that does not exist", "dr_khan", 404, s.api.get("/patients/P999/readings", headers=khan))

    g = "Dashboard"
    knock(g, "Open the patient list without logging in (sent to the login page)", "anyone", 302, s.dash.get("/"))
    knock(g, "Read the live monitor's data without logging in", "anyone", 401, s.dash.get("/monitor/data"))
    knock(g, "Read P001's live latest reading without logging in", "anyone", 401, s.dash.get("/patient/P001/data"))
    s.dashboard_login("dr_khan")
    knock(g, "Open P002's page", "dr_khan", 403, s.dash.get("/patient/P002"))
    knock(g, "Open P002's trend chart", "dr_khan", 403, s.dash.get("/chart/P002.png"))
    knock(g, "Read P002's live latest reading", "dr_khan", 403, s.dash.get("/patient/P002/data"))
    knock(g, "Open the admin page", "dr_khan", 403, s.dash.get("/admin"))
    knock(g, "Save limits without the form token (cross-site request forgery)", "dr_khan", 400, s.dash.post("/thresholds/P001", data={}))

    g = "Doors that SHOULD open"
    knock(g, "Read their own patient P001's readings", "dr_khan", 200, s.api.get("/patients/P001/readings", headers=khan))
    knock(g, "Read their own readings", "patient_p001", 200, s.api.get("/patients/P001/readings", headers=patient))
    knock(g, "Open the audit log", "admin", 200, s.api.get("/admin/audit", headers=admin))
    knock(g, "Open the live monitor (own patients only)", "dr_khan", 200, s.api.get("/monitor", headers=khan))
    knock(g, "Send a reading with the right device key", "a real device", 200, s.reading("P001", now, NORMAL))
    knock(g, "Read their own patient P001's live latest reading on the dashboard", "dr_khan", 200, s.dash.get("/patient/P001/data"))

    with s.app.app_context():
        from app.api import conn
        logged = conn().execute("SELECT COUNT(*) FROM audit_log WHERE action LIKE 'refused:%' OR action = 'login:failed'").fetchone()[0]
    s.stop()
    return doors, logged


def report(doors, logged):
    ok = [d for d in doors if d[3] == d[4]]
    shut = [d for d in doors if d[0] != "Doors that SHOULD open"]
    lines = ["# Try the doors", "",
             f"**{len(ok)} of {len(doors)} doors behaved as expected.** {sum(1 for d in shut if d[3] == d[4])} of {len(shut)} doors stayed shut "
             f"for the wrong person, and {sum(1 for d in doors if d[0] == 'Doors that SHOULD open' and d[3] == d[4])} of {len(doors) - len(shut)} opened for the right one. "
             f"{logged} refused attempts were written to the audit log.", "",
             "Made by `python -m tools.try_the_doors` on a throw-away copy of the system (temporary database, made-up keys). "
             "HTTP codes: 200 OK, 302 sent to the login page, 400 bad request, 401 not logged in or bad key, 403 not allowed, "
             "404 not found, 429 locked after too many failed logins.", ""]
    group = None
    for g, door, who, expected, got in doors:
        if g != group:
            lines += ["", f"## {g}", "", "| Door | Who knocks | Expected | Got | Result |", "|---|---|---|---|---|"]
            group = g
        lines.append(f"| {door} | {who} | {expected} | {got} | {'PASS' if expected == got else '**FAIL**'} |")
    return "\n".join(lines) + "\n", len(ok) == len(doors)


def main():
    sys.stdout.reconfigure(errors="replace")       # never crash on a character the terminal cannot show
    doors, logged = run()
    text, all_ok = report(doors, logged)
    out = ROOT / "docs" / "results" / "try_the_doors.md"
    out.write_text(text, encoding="utf-8")
    for _, door, who, expected, got in doors:
        print(f"{'PASS' if expected == got else 'FAIL'}  {got}  {who:14s} {door}")
    print(text.splitlines()[2])
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
