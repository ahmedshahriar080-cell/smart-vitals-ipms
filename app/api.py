"""The Smart Vitals API (cloud side). Run: gunicorn "app.api:create_app()"  or  python -m app.api

  POST /ingest                      device feed: one reading per message (needs X-Device-Key)      R2, R9
  POST /auth/login                  username + password -> token                                   R5
  GET  /patients                    the patients this user may see, with latest status             R5, R8
  GET  /monitor                     live monitor: my patients' latest vitals and recent readings     R2, R8
  GET  /patients/<id>/readings      history of readings, in time order                             R6
  GET  /patients/<id>/alerts        history of alerts                                              R6
  GET  /alerts                      alerts for my patients (and escalates overdue ones)            R4
  POST /alerts/<id>/ack             clinician acknowledges an alert                                R4
  GET/PUT /patients/<id>/thresholds per-patient alert limits                                       R10
  GET  /notifications               my own alert and escalation notifications                      R4
  GET  /admin/audit, POST /admin/purge   audit log and data retention (admin only)                 R5, R7
"""
import json
import math
import os
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, current_app, g, jsonify, request

from svitals.alerts import AlertPolicy, update_alert_state
from svitals.cleaning import DELAY_LIMIT_S, clean_vitals, delay_seconds, is_frozen, is_usable, parse_time
from svitals.explain import reasons
from svitals.features import row_features
from svitals.labels import score_reading
from svitals.model_io import classify, load_model
from svitals.vitals import PLAUSIBLE, VITALS

from . import db as database
from .security import (DUMMY_HASH, LOCKOUT_MINUTES, MAKE_KEY, can_view, is_placeholder, make_token, read_token, same_secret,
                       too_many_failed_logins, verify_password)

ROOT = Path(__file__).resolve().parents[1]
RANK = {"Normal": 0, "Warning": 1, "Critical": 2}
LATE_ALERT_LIMIT_S = 15 * 60       # a Critical reading that arrives out of order can still raise an alert if under 15 minutes old
FUTURE_LIMIT_S = 5 * 60            # a reading may be measured at most 5 minutes after the server's time (small clock differences)


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE_PATH=os.environ.get("DATABASE_PATH", str(ROOT / "data" / "smartvitals.db")),
        SECRET_KEY=os.environ.get("SECRET_KEY", ""), DEVICE_KEY=os.environ.get("DEVICE_KEY", ""),
        MODEL_PATH=os.environ.get("MODEL_PATH", str(ROOT / "models" / "model.joblib")),
        TOKEN_MINUTES=int(os.environ.get("TOKEN_MINUTES", "60")), ESCALATE_MINUTES=int(os.environ.get("ESCALATE_MINUTES", "5")),
        OFFLINE_MINUTES=int(os.environ.get("OFFLINE_MINUTES", "5")), ALERT_CONFIRM_N=int(os.environ.get("ALERT_CONFIRM_N", "2")),
        NOW=lambda: datetime.now(timezone.utc))
    app.config.update(config or {})
    if is_placeholder(app.config["SECRET_KEY"]) or is_placeholder(app.config["DEVICE_KEY"]):
        raise RuntimeError("Set SECRET_KEY and DEVICE_KEY in .env to your own random values, not the change-me examples "
                           f"(make each with: {MAKE_KEY}). Keys are never kept in the code.")
    database.init_db(app.config["DATABASE_PATH"]).close()
    app.model, app.model_info = load_model(app.config["MODEL_PATH"])
    app.policy = AlertPolicy(confirm_n=app.config["ALERT_CONFIRM_N"])

    @app.teardown_appcontext
    def close_db(_):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"          # patient data is never kept in a browser or proxy cache
        return response

    register_routes(app)
    return app


# ---------------------------------------------------------------- helpers
def conn():
    if "db" not in g:
        g.db = database.connect(current_app.config["DATABASE_PATH"])
    return g.db


def now():
    return current_app.config["NOW"]()


def iso(t):
    return t.astimezone(timezone.utc).isoformat()


def nan_to_none(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else x


def none_to_nan(x):
    return float("nan") if x is None else float(x)


def audit(user, action, patient_id=None, detail=""):
    conn().execute("INSERT INTO audit_log(at, user_id, username, action, patient_id, detail) VALUES (?,?,?,?,?,?)",
                   (iso(now()), user["id"] if user else None, user["username"] if user else None, action, patient_id, detail))


def error(code, message):
    return jsonify({"error": message}), code


def login_required(*roles):
    """The caller must send 'Authorization: Bearer <token>' for a user in one of the roles."""
    def wrap(fn):
        @wraps(fn)
        def inner(*a, **kw):
            header = request.headers.get("Authorization", "")
            payload = read_token(header[7:], current_app.config["SECRET_KEY"]) if header.startswith("Bearer ") else None
            if not payload:
                return error(401, "log in first")
            row = conn().execute("SELECT * FROM users WHERE id = ?", (int(payload["sub"]),)).fetchone()
            if row is None:
                return error(401, "unknown user")
            user = dict(row)
            if roles and user["role"] not in roles:
                audit(user, "refused:role", detail=request.path)
                conn().commit()
                return error(403, "your role may not do this")
            g.user = user
            return fn(*a, **kw)
        return inner
    return wrap


def patient_or_refuse(patient_id):
    """None if the current user may see this patient, otherwise an error response. Refusals are logged."""
    if not can_view(conn(), g.user, patient_id):
        exists = conn().execute("SELECT 1 FROM patients WHERE id = ?", (patient_id,)).fetchone()
        audit(g.user, "refused:patient", patient_id, request.path)
        conn().commit()
        return error(403 if exists else 404, "you may not see this patient" if exists else "no such patient")
    return None


def reading_json(r):
    d = {k: r[k] for k in ["id", "measured_at", "received_at", "status", "source", "p_critical", "flags"] + VITALS}
    d["flags"] = [f for f in d["flags"].split(",") if f]
    return d


def alert_json(a):
    d = dict(a)
    d["vitals"], d["reasons"] = json.loads(d["vitals"]), json.loads(d["reasons"])
    d["flags"] = [f for f in d["flags"].split(",") if f]
    return d


# ---------------------------------------------------------------- classification of one reading
def apply_thresholds(rows, clean, status, source):
    """Per-patient limits (R10). Beyond a critical limit -> Critical; beyond a warning limit -> at least Warning."""
    notes = []
    for t in rows:
        v = clean.get(t["vital"])
        if v is None or v != v:
            continue
        if (t["crit_low"] is not None and v < t["crit_low"]) or (t["crit_high"] is not None and v > t["crit_high"]):
            status, source = "Critical", "threshold"
            notes.append(f"{t['vital']} {v:g} is beyond this patient's critical limit")
        elif status == "Normal" and ((t["warn_low"] is not None and v < t["warn_low"]) or (t["warn_high"] is not None and v > t["warn_high"])):
            status, source = "Warning", "threshold"
            notes.append(f"{t['vital']} {v:g} is beyond this patient's warning limit")
    return status, source, notes


def process_reading(patient, body, received, edge_flag=False):
    """Clean, classify, store and (maybe) alert for one new reading. Returns the JSON answer."""
    c = conn()
    measured = parse_time(body["measured_at"])
    diabetic = bool(patient["diabetic"])
    clean, flags, valid_core = clean_vitals({v: body.get(v) for v in VITALS}, diabetic)
    flags = [f for f in flags if not (f.startswith("missing:glucose") and not diabetic)]
    if delay_seconds(measured, received) > DELAY_LIMIT_S:
        flags.append("delayed")
    if edge_flag:
        flags.append("edge_critical")
    state = dict(c.execute("SELECT * FROM patient_state WHERE patient_id = ?", (patient["id"],)).fetchone())
    last_measured = parse_time(state["last_measured_at"]) if state["last_measured_at"] else None
    out_of_order = last_measured is not None and measured <= last_measured
    if out_of_order:
        flags.append("out_of_order")

    # history: the patient's readings just before this one in time (cleaned values as stored)
    hist = c.execute("SELECT * FROM readings WHERE patient_id = ? AND measured_at < ? ORDER BY measured_at DESC LIMIT 9",
                     (patient["id"], iso(measured))).fetchall()[::-1]
    hist_clean = [{v: none_to_nan(r[v]) for v in VITALS} for r in hist]
    as_tuple = lambda d: tuple(nan_to_none(d[v]) for v in VITALS)
    p_crit, source, notes = None, "model", []
    if is_frozen([as_tuple(h) for h in hist_clean], as_tuple(clean)):
        status, source = "NoData", "rule"
        flags.append("frozen_sensor")
    elif not is_usable(valid_core):
        status, source = "NoData", "rule"
        flags.append("sensor_dropout")
    else:
        feats = row_features(hist_clean[-4:], clean, {"risk_level": patient["risk_level"], "diabetic": diabetic})
        status, probs = classify(current_app.model, current_app.model_info, feats)
        p_crit = probs.get("Critical")
        # Safety floor: the model may raise a status above the points rule, never lower it. On the 30 held-out
        # (development) patients this cut the missed Critical readings from 33 to 22; on 120 new patients, recall for
        # Critical went from 0.952 to 0.973 (docs/results/independent_evaluation.md).
        rule_status = score_reading(clean, diabetic)["status"]
        if RANK[rule_status] > RANK[status]:
            notes.append(f"the points rule rates this reading {rule_status} (the model said {status})")
            status, source = rule_status, "rule"
        limits = c.execute("SELECT * FROM thresholds WHERE patient_id = ?", (patient["id"],)).fetchall()
        status, source, more = apply_thresholds(limits, clean, status, source)
        notes += more

    cur = c.execute("INSERT INTO readings(msg_id, patient_id, measured_at, received_at, heart_rate, spo2, systolic_bp, diastolic_bp,"
                    " temperature, glucose, status, source, p_critical, flags) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (body["message_id"], patient["id"], iso(measured), iso(received), *[nan_to_none(clean[v]) for v in VITALS],
                     status, source, p_crit, ",".join(flags)))
    reading_id = cur.lastrowid

    fire = False
    if status != "NoData":
        policy = current_app.policy
        if out_of_order:
            late_ok = (received - measured).total_seconds() <= LATE_ALERT_LIMIT_S
            if status == "Critical" and not state["episode_open"] and late_ok:
                fire, state["episode_open"], state["noncritical_streak"] = True, 1, 0
        else:
            new, fire = update_alert_state({"consec_critical": state["consec_critical"], "episode_open": bool(state["episode_open"]),
                                            "noncritical_streak": state["noncritical_streak"]}, status, p_crit, policy)
            state.update(new)
            state["episode_open"] = int(state["episode_open"])
    newest = measured if last_measured is None or measured > last_measured else last_measured
    c.execute("UPDATE patient_state SET consec_critical=?, episode_open=?, noncritical_streak=?, last_measured_at=?, last_seen_at=? "
              "WHERE patient_id=?", (state["consec_critical"], state["episode_open"], state["noncritical_streak"], iso(newest),
                                     iso(received), patient["id"]))
    alert_id = None
    if fire:
        vitals = {v: clean[v] for v in VITALS if clean[v] == clean[v]}
        why = reasons(vitals, diabetic, p_crit) + notes
        cur = c.execute("INSERT INTO alerts(patient_id, clinician_id, reading_id, created_at, measured_at, vitals, reasons, p_critical,"
                        " source, flags) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (patient["id"], patient["clinician_id"], reading_id, iso(received), iso(measured), json.dumps(vitals),
                         json.dumps(why), p_crit, source, ",".join(f for f in flags if f in ("delayed", "out_of_order"))))
        alert_id = cur.lastrowid
        notify_clinician(c, patient, alert_id, vitals, measured, received)
    c.commit()
    return {"result": "stored", "reading_id": reading_id, "status": status, "flags": flags, "alert_id": alert_id}


def notify_clinician(c, patient, alert_id, vitals, measured, received):
    """The automated alert (R4). In this prototype the 'send' is a row in the notifications outbox plus a log line;
    a real deployment would connect the same function to e-mail, SMS or a pager."""
    text = ", ".join(f"{k} {v:g}" for k, v in vitals.items())
    subject = f"CRITICAL: patient {patient['id']}"
    body = f"Patient {patient['id']} · measured {iso(measured)} · vitals: {text}"
    c.execute("INSERT INTO notifications(created_at, recipient_id, subject, body, alert_id) VALUES (?,?,?,?,?)",
              (iso(received), patient["clinician_id"], subject, body, alert_id))
    current_app.logger.warning("ALERT to clinician %s: %s | %s", patient["clinician_id"], subject, body)


def escalate_overdue(c, at, minutes):
    """Alarm-fatigue control: an alert nobody has acknowledged after `minutes` is escalated once, to the admins."""
    cutoff = iso(at - timedelta(minutes=minutes))
    rows = c.execute("SELECT * FROM alerts WHERE acknowledged_at IS NULL AND escalated_at IS NULL AND created_at <= ?", (cutoff,)).fetchall()
    admins = [r["id"] for r in c.execute("SELECT id FROM users WHERE role = 'admin'")]
    for a in rows:
        c.execute("UPDATE alerts SET escalated_at = ? WHERE id = ?", (iso(at), a["id"]))
        for admin in admins:
            c.execute("INSERT INTO notifications(created_at, recipient_id, subject, body, alert_id) VALUES (?,?,?,?,?)",
                      (iso(at), admin, f"ESCALATED: patient {a['patient_id']}", f"Alert {a['id']} not acknowledged for {minutes} minutes", a["id"]))
    c.commit()
    return len(rows)


# ---------------------------------------------------------------- routes
def register_routes(app):
    @app.get("/health")
    def health():
        return jsonify({"ok": True, "model": app.model_info["name"]})

    @app.post("/ingest")
    def ingest():
        if not same_secret(request.headers.get("X-Device-Key"), app.config["DEVICE_KEY"]):
            return error(401, "bad device key")
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return error(400, "send a JSON object")
        mid, pid = body.get("message_id"), body.get("patient_id")
        if not isinstance(mid, str) or not mid or len(mid) > 80 or not isinstance(pid, str):
            return error(400, "message_id and patient_id must be text")
        try:
            measured = parse_time(body.get("measured_at"))
        except ValueError:
            return error(400, "measured_at must be an ISO 8601 time")
        # A device whose clock runs ahead would make its reading the patient's "latest" for as long as the clock is wrong,
        # and every real reading after it would look out of order. Refuse it, so the device can be fixed.
        if (measured - now()).total_seconds() > FUTURE_LIMIT_S:
            current_app.logger.warning("reading %s refused: measured_at %s is in the future", mid, iso(measured))
            return error(400, "measured_at is in the future: check the device's clock")
        c = conn()
        patient = c.execute("SELECT * FROM patients WHERE id = ?", (pid,)).fetchone()
        if patient is None:
            return error(404, "unknown patient")
        if c.execute("SELECT 1 FROM readings WHERE msg_id = ?", (mid,)).fetchone():     # the same message sent twice (MQTT QoS 1)
            return jsonify({"result": "duplicate", "ignored": True})
        answer = process_reading(dict(patient), body, now(), bool(body.get("edge_critical")))
        escalate_overdue(c, now(), app.config["ESCALATE_MINUTES"])   # on time even when nobody has a page open
        return jsonify(answer)

    @app.post("/auth/login")
    def login():
        body = request.get_json(silent=True) or {}
        username, password = str(body.get("username", "")), str(body.get("password", ""))
        c, at = conn(), now()
        if too_many_failed_logins(c, username, at):
            return error(429, f"too many failed logins: wait {LOCKOUT_MINUTES} minutes")
        row = c.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        password_ok = verify_password(password, row["password_hash"] if row else DUMMY_HASH)   # same work either way
        if row is None or not password_ok:
            c.execute("INSERT INTO login_attempts(username, at) VALUES (?,?)", (username, iso(at)))
            audit(None, "login:failed", detail=username)
            c.commit()
            return error(401, "wrong username or password")
        user = dict(row)
        audit(user, "login")
        c.commit()
        return jsonify({"token": make_token(user, app.config["SECRET_KEY"], app.config["TOKEN_MINUTES"]), "role": user["role"],
                        "name": user["display_name"], "user_id": user["id"]})

    @app.get("/patients")
    @login_required()
    def patients():
        c, user, at = conn(), g.user, now()
        if user["role"] == "admin":
            rows = c.execute("SELECT * FROM patients ORDER BY id").fetchall()
        elif user["role"] == "clinician":
            rows = c.execute("SELECT * FROM patients WHERE clinician_id = ? ORDER BY id", (user["id"],)).fetchall()
        else:
            rows = c.execute("SELECT * FROM patients WHERE id = ?", (user["patient_id"],)).fetchall()
        out = []
        for p in rows:
            last = c.execute("SELECT status, measured_at FROM readings WHERE patient_id = ? ORDER BY measured_at DESC LIMIT 1", (p["id"],)).fetchone()
            seen = c.execute("SELECT last_seen_at FROM patient_state WHERE patient_id = ?", (p["id"],)).fetchone()["last_seen_at"]
            offline = seen is None or (at - parse_time(seen)) > timedelta(minutes=app.config["OFFLINE_MINUTES"])
            open_alerts = c.execute("SELECT COUNT(*) FROM alerts WHERE patient_id = ? AND acknowledged_at IS NULL", (p["id"],)).fetchone()[0]
            out.append({"id": p["id"], "risk_level": p["risk_level"], "diabetic": bool(p["diabetic"]), "age": p["age"],
                        "conditions": p["conditions"], "last_status": last["status"] if last else None,
                        "last_measured_at": last["measured_at"] if last else None, "sensor_offline": offline, "open_alerts": open_alerts})
        audit(user, "list:patients", detail=str(len(out)))
        c.commit()
        return jsonify(out)

    @app.get("/monitor")
    @login_required("clinician", "admin")
    def monitor():
        """Live monitor (R2, R4, R8): for each of MY patients, the latest vitals, the heart rate of up to 60 readings from the last `minutes`
        and the open (not yet acknowledged) alerts, in one request, so the dashboard can update without reloading the page.
        Same access rule as /patients. Overdue alerts are escalated here too, so escalation happens on time while a board is open.
        ?patient=P005 asks for one patient only (the live patient page); a patient I may not see gives an empty list."""
        c, user, at = conn(), g.user, now()
        try:
            minutes = min(max(int(request.args.get("minutes", 30)), 5), 120)
        except ValueError:
            return error(400, "minutes must be a whole number")
        escalate_overdue(c, at, app.config["ESCALATE_MINUTES"])
        if user["role"] == "admin":
            rows = c.execute("SELECT * FROM patients ORDER BY id").fetchall()
        else:
            rows = c.execute("SELECT * FROM patients WHERE clinician_id = ? ORDER BY id", (user["id"],)).fetchall()
        one = request.args.get("patient")
        if one is not None:
            rows = [p for p in rows if p["id"] == one]
        since = iso(at - timedelta(minutes=minutes))
        out = []
        for p in rows:
            # At most the 60 newest readings: exactly what the page draws, so each update stays small.
            series = c.execute("SELECT measured_at, heart_rate, spo2, systolic_bp, diastolic_bp, temperature, glucose, status, p_critical "
                               "FROM readings WHERE patient_id = ? AND measured_at >= ? ORDER BY measured_at DESC LIMIT 60", (p["id"], since)).fetchall()[::-1]
            if not series:
                series = c.execute("SELECT measured_at, heart_rate, spo2, systolic_bp, diastolic_bp, temperature, glucose, status, p_critical "
                                   "FROM readings WHERE patient_id = ? ORDER BY measured_at DESC LIMIT 1", (p["id"],)).fetchall()
            seen = c.execute("SELECT last_seen_at FROM patient_state WHERE patient_id = ?", (p["id"],)).fetchone()["last_seen_at"]
            offline = seen is None or (at - parse_time(seen)) > timedelta(minutes=app.config["OFFLINE_MINUTES"])
            open_rows = c.execute("SELECT id, created_at, measured_at, escalated_at, reasons, p_critical FROM alerts "
                               "WHERE patient_id = ? AND acknowledged_at IS NULL ORDER BY created_at DESC LIMIT 5", (p["id"],)).fetchall()
            open_alerts = c.execute("SELECT COUNT(*) FROM alerts WHERE patient_id = ? AND acknowledged_at IS NULL", (p["id"],)).fetchone()[0]
            latest = {k: nan_to_none(v) if isinstance(v, float) else v for k, v in dict(series[-1]).items()} if series else None
            out.append({"id": p["id"], "risk_level": p["risk_level"], "diabetic": bool(p["diabetic"]), "conditions": p["conditions"],
                        "age": p["age"], "sensor_offline": offline, "last_seen_at": seen, "open_alerts": open_alerts, "latest": latest,
                        # the newest 5 open alerts, for the board's alert banner; age_s = seconds since the alert was raised
                        "alerts": [{"id": a["id"], "measured_at": a["measured_at"], "escalated": a["escalated_at"] is not None,
                                    "age_s": int((at - parse_time(a["created_at"])).total_seconds()), "reasons": json.loads(a["reasons"]),
                                    "p_critical": a["p_critical"]} for a in open_rows],
                        # heart rate of each reading, and how many seconds before `at` it was measured (small numbers, not timestamps)
                        "hr": [nan_to_none(r["heart_rate"]) for r in series],
                        "hr_age_s": [int((at - parse_time(r["measured_at"])).total_seconds()) for r in series]})
            if one is not None and series:        # the live patient page: every vital, the newest readings and the reading from about an hour ago
                out[-1]["series"] = {k: [nan_to_none(r[k]) for r in series] for k in ("heart_rate", "spo2", "systolic_bp", "diastolic_bp", "temperature", "glucose")}
                out[-1]["recent"] = [{k: nan_to_none(v) if isinstance(v, float) else v for k, v in dict(r).items()} for r in series[-8:][::-1]]
                ref = c.execute("SELECT measured_at, heart_rate, spo2, systolic_bp, diastolic_bp, temperature, glucose FROM readings "
                                "WHERE patient_id = ? AND measured_at <= ? ORDER BY measured_at DESC LIMIT 1",
                                (p["id"], iso(parse_time(series[-1]["measured_at"]) - timedelta(minutes=60)))).fetchone()
                out[-1]["hour_ago"] = {k: nan_to_none(v) if isinstance(v, float) else v for k, v in dict(ref).items()} if ref else None
        # An export (the dashboard's CSV download) is always logged: patient data is leaving the system.
        if request.args.get("purpose") == "export":
            audit(user, "export:csv", detail=str(len(out)))
            c.commit()
        # Log the view, but at most once every 5 minutes per user: the page asks every few seconds,
        # and logging every request would bury the entries that matter (logins, changes, refusals).
        last = c.execute("SELECT at FROM audit_log WHERE user_id = ? AND action = 'view:monitor' ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
        if last is None or at - parse_time(last["at"]) > timedelta(minutes=5):
            audit(user, "view:monitor", detail=str(len(out)))
            c.commit()
        return jsonify({"at": iso(at), "minutes": minutes, "escalate_minutes": app.config["ESCALATE_MINUTES"], "patients": out})

    @app.get("/patients/<pid>/readings")
    @login_required()
    def readings(pid):
        refused = patient_or_refuse(pid)
        if refused:
            return refused
        try:
            hours = min(float(request.args.get("hours", 6)), 72)        # at most 3 days in one answer
            end = request.args.get("until")
            until = parse_time(end) if end else now()
        except ValueError:
            return error(400, "hours must be a number and until an ISO 8601 time")
        if not hours > 0:                                               # also refuses "nan"
            return error(400, "hours must be more than 0")
        since = until - timedelta(hours=hours)
        sql, args = "SELECT * FROM readings WHERE patient_id = ? AND measured_at >= ? AND measured_at <= ?", [pid, iso(since), iso(until)]
        if request.args.get("status") in ("Normal", "Warning", "Critical"):          # Records: only one status
            sql += " AND status = ?"
            args.append(request.args["status"])
        newest = request.args.get("newest", type=int)                                 # Records: only the newest N, newest first
        sql += " ORDER BY measured_at DESC LIMIT ?" if newest else " ORDER BY measured_at"
        rows = conn().execute(sql, args + ([max(1, min(newest, 500))] if newest else [])).fetchall()
        audit(g.user, "view:readings", pid)
        conn().commit()
        return jsonify([reading_json(r) for r in rows])

    @app.get("/patients/<pid>/alerts")
    @login_required()
    def patient_alerts(pid):
        refused = patient_or_refuse(pid)
        if refused:
            return refused
        rows = conn().execute("SELECT * FROM alerts WHERE patient_id = ? ORDER BY created_at", (pid,)).fetchall()
        audit(g.user, "view:alerts", pid)
        conn().commit()
        return jsonify([alert_json(a) for a in rows])

    @app.get("/alerts")
    @login_required("clinician", "admin")
    def alerts():
        c = conn()
        escalate_overdue(c, now(), app.config["ESCALATE_MINUTES"])
        where = "" if g.user["role"] == "admin" else "WHERE clinician_id = ?"
        args = () if g.user["role"] == "admin" else (g.user["id"],)
        rows = c.execute(f"SELECT alerts.*, u.username AS acknowledged_by_name FROM alerts LEFT JOIN users u ON u.id = alerts.acknowledged_by "
                         f"{where.replace('clinician_id', 'alerts.clinician_id')} ORDER BY created_at DESC LIMIT 200", args).fetchall()
        return jsonify([alert_json(a) for a in rows])

    @app.post("/alerts/<int:alert_id>/ack")
    @login_required("clinician", "admin")
    def acknowledge(alert_id):
        c = conn()
        a = c.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
        if a is None:
            return error(404, "no such alert")
        refused = patient_or_refuse(a["patient_id"])
        if refused:
            return refused
        c.execute("UPDATE alerts SET acknowledged_by = COALESCE(acknowledged_by, ?), acknowledged_at = COALESCE(acknowledged_at, ?) WHERE id = ?",
                  (g.user["id"], iso(now()), alert_id))
        audit(g.user, "ack:alert", a["patient_id"], str(alert_id))
        c.commit()
        return jsonify({"acknowledged": alert_id})

    @app.get("/patients/<pid>/thresholds")
    @login_required("clinician", "admin")
    def get_thresholds(pid):
        refused = patient_or_refuse(pid)
        if refused:
            return refused
        rows = conn().execute("SELECT * FROM thresholds WHERE patient_id = ?", (pid,)).fetchall()
        return jsonify({r["vital"]: {k: r[k] for k in ("warn_low", "warn_high", "crit_low", "crit_high")} for r in rows})

    @app.put("/patients/<pid>/thresholds")
    @login_required("clinician", "admin")
    def put_thresholds(pid):
        refused = patient_or_refuse(pid)
        if refused:
            return refused
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not body:
            return error(400, "send {vital: {warn_low, warn_high, crit_low, crit_high}}")
        clean_rows = []
        for vital, lim in body.items():
            if vital not in VITALS or not isinstance(lim, dict):
                return error(400, f"unknown vital: {vital}")
            vals = {}
            for k in ("warn_low", "warn_high", "crit_low", "crit_high"):
                x = lim.get(k)
                if x is None:
                    vals[k] = None
                    continue
                lo, hi = PLAUSIBLE[vital]
                if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi:
                    return error(400, f"{vital}.{k} must be a number between {lo} and {hi}")
                vals[k] = float(x)
            order = [vals[k] for k in ("crit_low", "warn_low", "warn_high", "crit_high") if vals[k] is not None]
            if order != sorted(order) or len(set(order)) != len(order):
                return error(400, f"{vital}: limits must go crit_low < warn_low < warn_high < crit_high")
            clean_rows.append((vital, vals))
        c = conn()
        for vital, v in clean_rows:
            c.execute("INSERT OR REPLACE INTO thresholds(patient_id, vital, warn_low, warn_high, crit_low, crit_high, set_by, set_at)"
                      " VALUES (?,?,?,?,?,?,?,?)", (pid, vital, v["warn_low"], v["warn_high"], v["crit_low"], v["crit_high"], g.user["id"], iso(now())))
        audit(g.user, "set:thresholds", pid, ",".join(v for v, _ in clean_rows))
        c.commit()
        return jsonify({"saved": [v for v, _ in clean_rows]})

    @app.get("/notifications")
    @login_required("clinician", "admin")
    def my_notifications():
        """R4: the alerts and escalations sent to the CALLER only (newest 20). Unread = its alert is not acknowledged yet."""
        rows = conn().execute(
            "SELECT n.id, n.created_at, n.subject, n.body, n.alert_id, a.patient_id, a.acknowledged_at, a.escalated_at "
            "FROM notifications n LEFT JOIN alerts a ON a.id = n.alert_id "
            "WHERE n.recipient_id = ? ORDER BY n.created_at DESC, n.id DESC LIMIT 20", (g.user["id"],)).fetchall()
        items = [dict(r) for r in rows]
        # open_alerts: every alert the caller may see that nobody has acknowledged (their own patients; an admin: the whole
        # ward). The sidebar shows it, so it always matches the Alerts page and the board. An admin is notified only of
        # escalations, so for an admin "unread" (the bell) can be lower than open_alerts.
        if g.user["role"] == "admin":
            open_alerts = conn().execute("SELECT COUNT(*) FROM alerts WHERE acknowledged_at IS NULL").fetchone()[0]
        else:
            open_alerts = conn().execute("SELECT COUNT(*) FROM alerts a JOIN patients p ON p.id = a.patient_id "
                                         "WHERE p.clinician_id = ? AND a.acknowledged_at IS NULL", (g.user["id"],)).fetchone()[0]
        return jsonify({"unread": sum(1 for i in items if i["alert_id"] and not i["acknowledged_at"]), "open_alerts": open_alerts, "items": items})

    @app.get("/admin/audit")
    @login_required("admin")
    def audit_log():
        rows = conn().execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 200").fetchall()
        return jsonify([dict(r) for r in rows])

    @app.post("/admin/purge")
    @login_required("admin")
    def purge():
        """Storage limitation (UK GDPR): delete readings, acknowledged alerts, notifications and failed-login records older
        than `days`. An alert nobody has acknowledged is never deleted (it still needs a clinician), nor is its reading.
        The audit log is kept: it is the record of who did what."""
        days = (request.get_json(silent=True) or {}).get("days")
        if isinstance(days, bool) or not isinstance(days, int) or days < 1:
            return error(400, "days must be a whole number of at least 1")
        cutoff = iso(now() - timedelta(days=days))
        c = conn()
        old = "SELECT id FROM alerts WHERE created_at < ? AND acknowledged_at IS NOT NULL"
        c.execute(f"DELETE FROM notifications WHERE alert_id IN ({old})", (cutoff,))        # first: they point at the alerts
        n_alerts = c.execute(f"DELETE FROM alerts WHERE id IN ({old})", (cutoff,)).rowcount
        c.execute("DELETE FROM notifications WHERE created_at < ? AND alert_id IS NULL", (cutoff,))
        n_readings = c.execute("DELETE FROM readings WHERE measured_at < ? AND id NOT IN (SELECT reading_id FROM alerts)", (cutoff,)).rowcount
        c.execute("DELETE FROM login_attempts WHERE at < ?", (cutoff,))
        audit(g.user, "purge", detail=f"older than {days} days: {n_readings} readings, {n_alerts} alerts")
        c.commit()
        return jsonify({"readings_deleted": n_readings, "alerts_deleted": n_alerts})


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
