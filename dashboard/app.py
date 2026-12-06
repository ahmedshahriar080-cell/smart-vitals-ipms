"""The clinician and admin dashboard (R5, R8, R10). Run: gunicorn "dashboard.app:create_app()"  or  python -m dashboard.app"""
import csv
import hmac
import io
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import requests
from flask import Flask, abort, flash, make_response, redirect, render_template, request, session, url_for, jsonify

from svitals.labels import score_reading
from svitals.vitals import CORE, NAMES, UNITS, VITALS

# The charts use Inter, like the pages: the font files are bundled in dashboard/static/fonts (SIL Open Font License)
_INTER = sorted((Path(__file__).parent / "static" / "fonts").glob("Inter-*.otf"))
for _font in _INTER:
    font_manager.fontManager.addfont(str(_font))
plt.rcParams.update({"axes.titleweight": "semibold", "axes.titlepad": 8, **({"font.family": "Inter"} if _INTER else {})})

GAP_SECONDS = 10 * 60          # a silence longer than this is drawn as a gap in the trend line
# The smallest range each trend panel shows, so small sensor noise does not fill the whole panel and look dramatic
MIN_SPAN = {"heart_rate": 50, "spo2": 10, "systolic_bp": 70, "temperature": 3, "glucose": 120}


def theme_chart_colours():
    """The trend chart's colours, read from the "chart-colours" line at the end of the theme file, so a whole new look
    (pages and chart) is one file: dashboard/templates/_theme.html. Falls back to plain colours if the line is missing."""
    text = (Path(__file__).parent / "templates" / "_theme.html").read_text(encoding="utf-8")
    found = re.search(r"chart-colours:\s*(\{.*\})\s*#\}", text)
    if found:
        return json.loads(found.group(1))
    return {"bg": "#ffffff", "ink": "#111111", "muted": "#555555", "grid": "#dddddd", "main": "#111111", "second": "#2563eb",
            "band": {"1": ["#f59e0b", 0.16], "2": ["#d97706", 0.2], "3": ["#dc2626", 0.2]},
            "status": {"Normal": "#2563eb", "Warning": "#d97706", "Critical": "#dc2626", "NoData": "#777777"}}


_THEME = theme_chart_colours()
STATUS_COLOUR = _THEME["status"]                                    # status dots on the chart: Normal, Warning, Critical, no data


# The pages' own inline scripts and styles are allowed; nothing is loaded from any other site.
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(API_URL=os.environ.get("API_URL", "http://127.0.0.1:5000"), SECRET_KEY=os.environ.get("SECRET_KEY", ""),
                      REFRESH_SECONDS=int(os.environ.get("REFRESH_SECONDS", "15")),
                      MONITOR_SECONDS=int(os.environ.get("MONITOR_SECONDS", "5")), SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax",
                      PERMANENT_SESSION_LIFETIME=timedelta(minutes=int(os.environ.get("TOKEN_MINUTES", "60"))))   # "Remember this session": never longer than the API's sign-in token
    app.config.update(config or {})
    if not app.config["SECRET_KEY"] or "change-me" in app.config["SECRET_KEY"].lower():
        raise RuntimeError("Set SECRET_KEY in .env to your own random value, not the change-me example (see .env.example).")

    @app.after_request
    def security_headers(response):
        """Browser protections: no other site may show these pages in a frame (so nobody can trick a clinician into
        pressing Acknowledge), scripts, styles and fonts only from this site, and patient pages never cached."""
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.endpoint != "static":
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    def api(method, path, **kw):
        """Call the API as the logged-in user. Returns (status code, json)."""
        headers = {"Authorization": "Bearer " + session.get("token", "")}
        try:
            r = requests.request(method, app.config["API_URL"] + path, headers=headers, timeout=10, **kw)
        except requests.RequestException:
            abort(502, "The API cannot be reached. Is it running? Start it with: python -m app.api")
        try:
            return r.status_code, r.json()
        except ValueError:
            return r.status_code, {}

    def need_login():
        return redirect(url_for("login"))

    def csrf_ok():
        return hmac.compare_digest(request.form.get("csrf", ""), session.get("csrf", "x"))

    def my_notifications():
        """The notifications panel's data. Never breaks a page: if the API is down or says no, the panel is empty."""
        empty = {"unread": 0, "open_alerts": 0, "items": []}
        if "token" not in session or session.get("role") not in ("clinician", "admin") or request.endpoint == "monitor_data":
            return empty                                     # the board's live update has no notifications panel: do not ask
        try:
            r = requests.get(app.config["API_URL"] + "/notifications", timeout=5,
                             headers={"Authorization": "Bearer " + session.get("token", "")})
            return r.json() if r.status_code == 200 else empty
        except (requests.RequestException, ValueError):
            return empty

    @app.context_processor
    def inject():
        session.setdefault("csrf", secrets.token_hex(16))
        name = session.get("name") or ""
        return {"csrf": session["csrf"], "user": session.get("name"), "role": session.get("role"),
                "initials": "".join(w[0] for w in name.split() if w[:1].isalpha())[:2].upper(), "colour": STATUS_COLOUR,
                "refresh": app.config["REFRESH_SECONDS"], "poll": app.config["MONITOR_SECONDS"], "NAMES": NAMES, "UNITS": UNITS, "VITALS": VITALS,
                "session_minutes": int(app.config["PERMANENT_SESSION_LIFETIME"].total_seconds() // 60),
                "notes": my_notifications()}

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            if not csrf_ok():
                abort(400, "bad form token")
            try:
                r = requests.post(app.config["API_URL"] + "/auth/login", json={"username": request.form.get("username", ""),
                                                                               "password": request.form.get("password", "")}, timeout=10)
            except requests.RequestException:
                abort(502, "The API cannot be reached. Is it running? Start it with: python -m app.api")
            if r.status_code == 200:
                data = r.json()
                session.clear()
                session.update(token=data["token"], name=data["name"], role=data["role"], csrf=secrets.token_hex(16))
                session.permanent = request.form.get("remember") == "on"   # ticked: survives closing the browser, up to the token's 60 minutes
                return redirect(url_for("home"))
            flash(r.json().get("error", "login failed"), "error")
            return render_template("login.html", username=request.form.get("username", "")[:64])
        return render_template("login.html", username="")

    @app.post("/logout")
    def logout():
        if csrf_ok():
            session.clear()
        return redirect(url_for("login"))

    def board_data():
        """The board's data (Ward Overview and Patient List): from the API's /monitor for clinicians and admins, or the patient's own row."""
        if session.get("role") in ("clinician", "admin"):
            return api("GET", "/monitor", params={"minutes": 30})
        code, patients = api("GET", "/patients")
        if code != 200:
            return code, patients
        out = []
        for p in patients:
            _, readings = api("GET", f"/patients/{p['id']}/readings", params={"hours": 1})
            readings = readings[-60:] if isinstance(readings, list) else []
            now = datetime.now(timezone.utc)
            out.append({**p, "last_seen_at": p.get("last_measured_at"), "latest": readings[-1] if readings else None,
                        "hr": [r["heart_rate"] for r in readings],
                        "hr_age_s": [int((now - datetime.fromisoformat(r["measured_at"])).total_seconds()) for r in readings]})
        return 200, {"at": datetime.now(timezone.utc).isoformat(), "patients": out}

    def selected(board, args):
        """The Ward Overview's one selected patient: ?p=P004 (default: the most urgent), the chart's vital ?v= and
        hours ?h=. The vitals, score and status come from the same board rows as everything else on the page; the
        change from about an hour ago comes from the API's /monitor for that one patient, through patient_view,
        exactly as on the patient's own page."""
        everyone = board["rows"] + board["offline"]
        if not everyone or session.get("role") not in ("clinician", "admin"):
            return None
        row = next((r for r in everyone if r["id"] == args.get("p")), None) or \
            next((r for r in everyone if r["id"] == board["summary"]["focus"]), everyone[0])
        tabs = [(k, label) for k, label in VITAL_TABS if k != "glucose" or row["diabetic"]]
        vital = args.get("v") if args.get("v") in dict(tabs) else "heart_rate"
        hours = args.get("h") if args.get("h") in CHART_HOURS else "6"
        changes = {}
        code, one = api("GET", "/monitor", params={"minutes": 5, "patient": row["id"]})
        info = (one.get("patients") or [None])[0] if code == 200 else None
        if info and info.get("latest"):
            pv = patient_view(info, info["latest"], info.get("series", {}), info.get("hr_age_s", []), info.get("hour_ago"), [], one["at"])
            changes = {c["key"]: c["change"] for c in pv["cards"]}
        return {"row": row, "vital": vital, "hours": hours, "tabs": tabs, "changes": changes,
                "alerts": [a for a in board["banner"] if a["pid"] == row["id"]],
                "chart_t": int(datetime.now(timezone.utc).timestamp() // 60)}    # the chart is redrawn once a minute

    def board_page(view):
        if "token" not in session:
            return need_login()
        code, data = board_data()
        if code == 401:
            session.clear()
            return need_login()
        if code != 200:
            abort(code)
        board = build_board(data)
        return render_template("home.html", board=board, sel=selected(board, request.args) if view == "overview" else None,
                               view=view, poll=app.config["MONITOR_SECONDS"])

    @app.get("/")
    def home():
        """The Ward Overview: the ward at a glance, a patient selector and one selected patient's monitoring panel."""
        return board_page("overview")

    @app.get("/patients")
    def patient_list():
        """The Patient List: every patient as one card, most urgent first; a card selects that patient on the overview."""
        return board_page("list")

    @app.get("/export.csv")
    def export_csv():
        """Quick action: the patient list as a CSV file (clinicians and admins). It uses the same access rules as the board,
        so a clinician gets only their own patients, and the API writes every export to the audit log."""
        if "token" not in session:
            return need_login()
        if session.get("role") not in ("clinician", "admin"):
            abort(403)
        code, data = api("GET", "/monitor", params={"minutes": 30, "purpose": "export"})
        if code == 401:
            session.clear()
            return need_login()
        if code != 200:
            abort(code)
        board = build_board(data)
        when = reading_times(data)
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["patient", "risk", "age", "conditions", "last_reading_utc", "heart_rate_bpm", "spo2_pct", "bp_mmHg",
                    "temperature_C", "glucose_mg_dL", "score", "status", "open_alerts", "sensor_offline"])
        for r in [r for lane in board["lanes"] for r in lane["rows"]] + board["offline"]:   # the same order as the screen
            cells = {c["key"]: ("" if c["text"] == "–" else c["text"]) for c in r["cells"]}     # no reading: an empty cell
            w.writerow([csv_cell(x) for x in (r["id"], r["risk"], r["age"], "; ".join(r["conditions"]), when.get(r["id"], ""),
                        cells.get("heart_rate"), cells.get("spo2"), cells.get("bp"), cells.get("temperature"), cells.get("glucose"),
                        r["score"], r["status"] or "no decision", r["open_alerts"], "yes" if r["offline"] else "no")])
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
        resp = make_response(out.getvalue())
        resp.headers["Content-Type"] = "text/csv; charset=utf-8"
        resp.headers["Content-Disposition"] = f'attachment; filename="smart-vitals-ward-{stamp}.csv"'
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get("/records")
    def records():
        """Records, in two tabs. Vitals history: readings, newest first, filtered by patient, status and period.
        Alert log: every alert's outcome (who acknowledged it and how fast, or that it was escalated). Acting on open alerts
        stays on the Alerts page. Clinicians and admins, with the same access rules as the board (the API decides)."""
        if "token" not in session:
            return need_login()
        if session.get("role") not in ("clinician", "admin"):
            abort(403, "Records are for clinicians and admins")
        code, patients = api("GET", "/patients")
        if code == 401:
            session.clear()
            return need_login()
        if code != 200:
            abort(code)
        view = "alerts" if request.args.get("view") == "alerts" else "history"
        if view == "alerts":
            code, alerts = api("GET", "/alerts")
            if code != 200:
                abort(code)
            return render_template("records.html", view=view, log=alert_log(alerts), patients=patients)
        mine = {p["id"]: p for p in patients}
        pid = request.args.get("patient") if request.args.get("patient") in mine else ""
        status = request.args.get("status") if request.args.get("status") in ("Normal", "Warning", "Critical") else ""
        hours = request.args.get("hours") if request.args.get("hours") in HISTORY_HOURS else "1"
        at = datetime.now(timezone.utc).isoformat()
        rows = []
        for p in ([mine[pid]] if pid else patients):
            params = {"hours": hours, "newest": HISTORY_ROWS}
            if status:
                params["status"] = status
            code, readings = api("GET", f"/patients/{p['id']}/readings", params=params)
            if code == 200:
                rows += [(p, r) for r in readings]
        rows.sort(key=lambda pr: pr[1]["measured_at"], reverse=True)
        history = []
        for p, r in rows[:HISTORY_ROWS]:
            b = build_board({"at": at, "patients": [{**p, "sensor_offline": False, "latest": r, "hr": [], "hr_age_s": []}]})
            row = (b["rows"] + b["offline"])[0]
            history.append({"time": r["measured_at"][:19].replace("T", " "), "pid": p["id"], "cells": row["cells"],
                            "score": row["score"], "status": r.get("status")})
        return render_template("records.html", view=view, history=history, patients=patients, more=len(rows) > HISTORY_ROWS,
                               f={"patient": pid, "status": status, "hours": hours}, HISTORY_HOURS=HISTORY_HOURS)

    @app.get("/settings")
    def settings():
        """Alert limits: every patient's own limits in one table, each with a link to change them.
        (Display settings such as the refresh interval live in the Settings pop-up, in the browser.)"""
        if "token" not in session:
            return need_login()
        if session.get("role") not in ("clinician", "admin"):
            abort(403, "Settings are for clinicians and admins")
        code, patients = api("GET", "/patients")
        if code == 401:
            session.clear()
            return need_login()
        if code != 200:
            abort(code)
        limits = {p["id"]: api("GET", f"/patients/{p['id']}/thresholds")[1] for p in patients}
        return render_template("settings.html", patients=patients, limits=limits)

    @app.get("/monitor")
    def monitor():
        """Old address of the live monitor: the Ward Overview is now live itself."""
        return redirect(url_for("home"))

    @app.get("/monitor/data")
    def monitor_data():
        """The board's new HTML (Ward Overview or, with ?view=list, the Patient List), fetched every few seconds and at once when a
        patient, vital or time range is chosen, instead of reloading the whole page. ?p=, ?v= and ?h= are the overview's choices."""
        if "token" not in session:
            return jsonify({"error": "log in first"}), 401
        code, data = board_data()
        if code == 401:
            session.clear()
        if code != 200:
            return jsonify(data), code
        board = build_board(data)
        view = "list" if request.args.get("view") == "list" else "overview"
        sel = selected(board, request.args) if view == "overview" else None
        return jsonify({"at": board["at"], "html": render_template("_board.html", board=board, sel=sel, view=view, poll=app.config["MONITOR_SECONDS"]),
                        "patients": [{"id": r["id"], "status": r["status"]} for r in board["rows"] + board["offline"]],
                        # every open alert, so the page can pop up the ones it has not seen yet
                        "alerts": [{"id": a["id"], "pid": a["pid"], "why": a["why"], "escalated": a["escalated"]} for a in board["banner"]]})

    @app.get("/patient/<pid>/data")
    def patient_data(pid):
        """The patient page's latest reading, fetched every few seconds (clinicians and admins), without reloading the page.
        Uses the API's /monitor for one patient, so the audit log is not filled by every refresh."""
        if "token" not in session:
            return jsonify({"error": "log in first"}), 401
        if session.get("role") not in ("clinician", "admin"):
            return jsonify({"error": "not available for this role"}), 403
        code, data = api("GET", "/monitor", params={"minutes": 5, "patient": pid})
        if code != 200:
            return jsonify(data), code
        if not data["patients"]:
            return jsonify({"error": "You may not see this patient"}), 403
        p = data["patients"][0]
        last = p.get("latest")
        if not last:
            return jsonify({"at": data["at"], "status": None, "pill": "", "strip": "", "health": "", "recent": ""})
        pv = patient_view(p, last, p.get("series", {}), p.get("hr_age_s", []), p.get("hour_ago"), p.get("recent", []), data["at"])
        parts = {part: render_template("_strip.html", part=part, last=last, strip=pv["strip"], pv=pv, info=p) for part in ("pill", "strip", "health", "recent")}
        return jsonify({"at": data["at"], "status": pv["status"], **parts})

    @app.get("/patient/<pid>")
    def patient(pid):
        if "token" not in session:
            return need_login()
        hours = request.args.get("hours") if request.args.get("hours") in CHART_HOURS else "6"
        code, readings = api("GET", f"/patients/{pid}/readings", params={"hours": hours})
        if code in (403, 404):
            abort(code, "You may not see this patient" if code == 403 else "No such patient")
        _, alerts = api("GET", f"/patients/{pid}/alerts")
        _, patients = api("GET", "/patients")
        info = next((p for p in patients if p["id"] == pid), {"id": pid})
        limits = api("GET", f"/patients/{pid}/thresholds")[1] if session["role"] != "patient" else {}
        last = readings[-1] if readings else None
        now_ = datetime.now(timezone.utc)
        pv = None
        if "risk_level" in info and last:
            newest = readings[-60:]
            series = {k: [r.get(k) for r in newest] for k in ("heart_rate", "spo2", "systolic_bp", "diastolic_bp", "temperature", "glucose")}
            ages = [int((now_ - datetime.fromisoformat(r["measured_at"])).total_seconds()) for r in newest]
            hour_back = datetime.fromisoformat(last["measured_at"]) - timedelta(minutes=60)
            hour_ago = next((r for r in reversed(readings) if datetime.fromisoformat(r["measured_at"]) <= hour_back), None)
            pv = patient_view(info, last, series, ages, hour_ago, readings[-8:][::-1], now_.isoformat())
        strip = pv["strip"] if pv else None
        # Real sensor problems only: "ignored:glucose" (glucose sent for a patient without diabetes) is not a fault.
        def tidy(flags):
            flags = [f for f in flags if not f.startswith("ignored:")]
            if any(f in ("sensor_dropout", "frozen_sensor") for f in flags):      # the cause says it all: drop the list of missing vitals
                flags = [f for f in flags if not f.startswith("missing:")]
            return flags
        flagged = [{**r, "flags": tidy(r["flags"])} for r in readings]
        flagged = [r for r in flagged if r["flags"]][-8:][::-1]
        return render_template("patient.html", pid=pid, info=info, readings=readings, alerts=alerts[::-1], limits=limits, last=last,
                               flagged=flagged, hours=hours, strip=strip, pv=pv, poll=app.config["MONITOR_SECONDS"])

    @app.get("/chart/<pid>.png")
    def chart(pid):
        if "token" not in session:
            abort(401)
        hours = request.args.get("hours") if request.args.get("hours") in CHART_HOURS else "6"
        code, readings = api("GET", f"/patients/{pid}/readings", params={"hours": hours})
        if code != 200:
            abort(code)
        alerts = api("GET", f"/patients/{pid}/alerts")[1]
        limits = api("GET", f"/patients/{pid}/thresholds")[1] if session["role"] != "patient" else {}
        vital = request.args.get("vital")
        png = draw_one(pid, vital, readings, alerts, limits) if vital in dict(VITAL_TABS) else draw_chart(pid, readings, alerts, limits)
        resp = make_response(png)
        resp.headers["Content-Type"] = "image/png"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.post("/ack/<int:alert_id>")
    def ack(alert_id):
        if "token" not in session:
            return need_login()
        if not csrf_ok():
            abort(400, "bad form token")
        code, body = api("POST", f"/alerts/{alert_id}/ack")
        flash("Alert acknowledged" if code == 200 else body.get("error", "could not acknowledge"), "ok" if code == 200 else "error")
        back = request.form.get("back", "")
        safe = back.startswith("/") and back[1:2] not in ("/", "\\")       # only a page of this site, never another website
        return redirect(back if safe else url_for("alerts"))

    @app.post("/thresholds/<pid>")
    def thresholds(pid):
        if "token" not in session:
            return need_login()
        if not csrf_ok():
            abort(400, "bad form token")
        body = {}
        for v in VITALS:
            lim = {}
            for k in ("warn_low", "warn_high", "crit_low", "crit_high"):
                raw = request.form.get(f"{v}.{k}", "").strip()
                if raw:
                    try:
                        lim[k] = float(raw)
                    except ValueError:
                        flash(f"{NAMES[v]} {k}: '{raw}' is not a number", "error")
                        return redirect(url_for("patient", pid=pid))
            if lim:
                body[v] = {k: lim.get(k) for k in ("warn_low", "warn_high", "crit_low", "crit_high")}
        if not body:
            flash("Enter at least one limit", "error")
            return redirect(url_for("patient", pid=pid))
        code, resp = api("PUT", f"/patients/{pid}/thresholds", json=body)
        flash("Limits saved for " + pid if code == 200 else resp.get("error", "could not save"), "ok" if code == 200 else "error")
        return redirect(url_for("patient", pid=pid))

    @app.get("/alerts")
    def alerts():
        if "token" not in session:
            return need_login()
        code, items = api("GET", "/alerts")
        if code == 403:
            abort(403, "Alerts are for clinicians and admins")
        return render_template("alerts.html", alerts=items)

    @app.get("/admin")
    def admin():
        if "token" not in session:
            return need_login()
        code, log = api("GET", "/admin/audit")
        if code != 200:
            abort(403, "Admins only")
        return render_template("admin.html", log=log)

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(502)
    def problem(e):
        return render_template("error.html", code=e.code, message=getattr(e, "description", "")), e.code

    return app


RANK = {"Critical": 0, "Warning": 1, "Normal": 2}
CELLS = [("heart_rate", "Heart rate", "bpm", 0), ("spo2", "SpO2", "%", 0), ("bp", "Blood pressure", "mmHg", 0),
         ("temperature", "Temperature", "°C", 1), ("glucose", "Glucose", "mg/dL", 0)]
SHORT = {"heart_rate": "HR", "spo2": "SpO2", "bp": "BP", "temperature": "Temp", "glucose": "Glu"}   # labels on the small vital tiles
LANES = [("act", "Act now", "Critical now, or an alert nobody has acknowledged yet"),
         ("watch", "Watch", "Warning, or the last reading was rejected"),
         ("stable", "Stable", "Normal readings: open a patient for details")]


def fmt(v, digits=0):
    return "–" if v is None else (f"{v:.{digits}f}" if digits else f"{v:.0f}")


def ago_text(seconds):
    if seconds is None:
        return "no readings yet"
    s = max(0, int(seconds))
    return f"{s} s ago" if s < 60 else f"{s // 60} min ago" if s < 3600 else f"{s // 3600} h ago"


def spark_path(hr, ages, width=120, height=28, pad=4):
    """SVG path of the last 60 heart-rate readings, evenly spaced. A gap of more than 2 minutes, or a missing
    value, breaks the line instead of drawing a false straight line. Returns (path, last x, last y) or None."""
    pts = list(zip(ages[-60:], hr[-60:]))
    vals = [v for _, v in pts if v is not None]
    if len(vals) < 2:
        return None
    lo, hi = min(vals) - pad, max(vals) + pad
    step = width / max(len(pts) - 1, 1)
    d, pen, prev, last = [], False, None, (0, 0)
    for i, (age, v) in enumerate(pts):
        if v is None or (prev is not None and prev - age > 120):
            pen = False
        if v is not None:
            x, y = i * step, height - 3 - (v - lo) / (hi - lo) * (height - 6)
            d.append(f"{'L' if pen else 'M'}{x:.1f} {y:.1f}")
            pen, last = True, (x, y)
        prev = age
    return " ".join(d), f"{last[0]:.1f}", f"{last[1]:.1f}"


PAD = {"heart_rate": 6, "spo2": 1, "bp": 6, "temperature": 0.3, "glucose": 10}       # how much room above and below a mini trend line
POINT_TEXT = {0: "In the normal range", 1: "Slightly out of range · 1 point", 2: "Out of range · 2 points", 3: "Far out of range · 3 points"}


def patient_view(info, latest, series, ages, hour_ago, recent, at):
    """Everything the patient page draws from the newest readings: one card per vital (value, change from about an
    hour ago, a mini trend line, what the points mean), the health summary and the recent readings.
    The same function serves the page and its live updates, so both always agree."""
    board = build_board({"at": at, "patients": [{**info, "latest": latest, "hr": [], "hr_age_s": []}]})
    strip = (board["rows"] + board["offline"])[0]
    cards = []
    for cell in strip["cells"]:
        if cell.get("hint"):                                     # glucose for a patient without diabetes: no card
            continue
        name = "systolic_bp" if cell["key"] == "bp" else cell["key"]
        vals = series.get(name, [])
        now_v = next((v for v in reversed(vals) if v is not None), None)
        ref = (hour_ago or {}).get(name)
        change = None
        if now_v is not None and ref is not None:
            d = round(now_v - ref, 1 if name == "temperature" else 0)
            change = {"way": "up" if d > 0 else "down" if d < 0 else "same", "by": fmt(abs(d), 1 if name == "temperature" else 0)}
        cards.append({**cell, "spark": spark_path(vals, ages, width=220, height=44, pad=PAD[cell["key"]]), "change": change,
                      "note": POINT_TEXT.get(cell["points"], "No reading")})
    out_of_range = [c for c in cards if c["points"]]
    level = "crit" if strip["status"] == "Critical" else "warn" if out_of_range or strip["status"] == "Warning" else "ok"
    headline = {"crit": "Needs a clinician now", "warn": f"{len(out_of_range) or 'Some'} vital{'s' if len(out_of_range) != 1 else ''} out of range",
                "ok": "All vitals in the normal range"}[level]
    rows = []
    for r in recent:
        b = build_board({"at": at, "patients": [{**info, "latest": r, "hr": [], "hr_age_s": []}]})
        row = (b["rows"] + b["offline"])[0]
        rows.append({"time": (r.get("measured_at") or "")[11:19], "cells": [c for c in row["cells"] if not c.get("hint")], "status": row["status"]})
    return {"strip": strip, "cards": cards, "level": level, "headline": headline, "recent": rows,
            "p_critical": strip["p_critical"], "score": strip["score"], "status": strip["status"]}


def build_board(data):
    """Turns the API's /monitor answer into rows for the Ward Overview and Patient List. Each vital gets its NEWS2-inspired points
    (0 to 3) from the same rule that labelled the training data, so the colours show why a patient is flagged."""
    at = datetime.fromisoformat(data["at"])
    rows, offline = [], []
    for p in data["patients"]:
        latest = p.get("latest") or {}
        status = latest.get("status") if latest.get("status") in RANK else None
        scored = score_reading({v: latest.get(v) for v in VITALS}, p.get("diabetic", False)) if latest else None
        per = scored["per_vital"] if scored else {}
        cells = []
        for key, label, unit, digits in CELLS:
            if key == "glucose" and not p.get("diabetic"):
                cells.append({"key": key, "label": label, "hint": "not monitored: no diabetes", "short": SHORT[key], "text": "n/a", "unit": "", "points": None, "na": True})
                continue
            if key == "bp":
                s, d = latest.get("systolic_bp"), latest.get("diastolic_bp")
                text = "–" if s is None and d is None else f"{fmt(s)}/{fmt(d)}"
                pts = max(per.get("systolic_bp", 0), per.get("diastolic_bp", 0)) if (s is not None or d is not None) else None
            else:
                v = latest.get(key)
                text, pts = fmt(v, digits), (per.get(key, 0) if v is not None else None)
            cells.append({"key": key, "label": label, "short": SHORT[key], "text": text, "unit": unit, "points": pts, "na": False})
        measured = latest.get("measured_at")
        age = (at - datetime.fromisoformat(measured)).total_seconds() if measured else None
        sp = spark_path(p.get("hr", []), p.get("hr_age_s", []), width=210, height=34)
        row = {"id": p["id"], "risk": {1: "Low", 2: "Medium", 3: "High"}.get(p.get("risk_level"), ""), "risk_level": p.get("risk_level"),
               "conditions": [c for c in (p.get("conditions") or "").split(",") if c], "offline": p.get("sensor_offline", False),
               "open_alerts": p.get("open_alerts", 0), "status": status, "rejected": bool(latest) and status is None, "cells": cells, "score": scored["total"] if scored else None,
               "p_critical": None if latest.get("p_critical") is None else round(latest["p_critical"] * 100),
               "hr": latest.get("heart_rate"), "ago": ago_text(age), "spark": sp,
               "ring": score_band(scored), "age": p.get("age"), "diabetic": bool(p.get("diabetic")),
               # a missing vital adds 0 points, so the score may be too low: the card says which are missing
               "missing": [NAMES[v] if v == "spo2" else NAMES[v].lower() for v in CORE if latest and latest.get(v) is None]}
        row["lane"] = "act" if status == "Critical" or row["open_alerts"] else "stable" if status == "Normal" else "watch"
        worrying = status in ("Critical", "Warning") or row["open_alerts"]
        (offline if row["offline"] and not worrying else rows).append(row)   # an offline patient is only tucked away if nothing is wrong
    rows.sort(key=lambda r: (RANK.get(r["status"], 3), -r["open_alerts"], r["id"]))
    allr = rows + offline
    counts = {"Critical": sum(r["status"] == "Critical" for r in allr), "Warning": sum(r["status"] == "Warning" for r in allr),
              "Normal": sum(r["status"] == "Normal" for r in allr), "Offline": sum(r["offline"] for r in allr),
              "alerts": sum(r["open_alerts"] for r in allr), "total": len(allr)}
    counts["streaming"] = counts["total"] - counts["Offline"]
    # The ward pulse bar: every patient counted once, in the lane they are in, or as offline if tucked away
    pulse = [("Critical", sum(r["status"] == "Critical" for r in rows), "crit"), ("Warning", sum(r["status"] == "Warning" for r in rows), "warn"),
             ("Normal", sum(r["status"] == "Normal" for r in rows), "ok"), ("No reading", sum(r["status"] is None for r in rows), "none"),
             ("Offline", len(offline), "off")]
    lanes = [{"key": k, "name": n, "rule": rule, "rows": [r for r in rows if r["lane"] == k]} for k, n, rule in LANES]
    stats = [x for x in pulse if x[0] != "No reading" or x[1]]          # the 4 boxes always show, even at 0
    return {"rows": rows, "offline": offline, "counts": counts, "at": data["at"], "banner": alert_banner(data),
            "lanes": lanes, "pulse": [x for x in pulse if x[1]], "stats": stats, "summary": ward_summary(lanes, offline, counts)}


def ward_summary(lanes, offline, counts):
    """The ward summary card: the board in a few plain sentences, written by fixed rules from the same rows
    (no AI, so every sentence can be traced to a reading or an alert). Also picks the patient to open first."""
    act, watch, stable = (lane["rows"] for lane in lanes)
    def worst(r):                                   # the vital that scores the most points, in words (the row shows the rest)
        bad = sorted((c for c in r["cells"] if c["points"]), key=lambda c: -c["points"])[:1]
        return ", ".join(f"{c['label'] if c['key'] == 'spo2' else c['label'].lower()}\u00a0{c['text']}\u00a0{c['unit']}".strip() for c in bad)
    items = []                                      # every patient who needs action, then every one to watch, most urgent first
    for r in act:                                   # each line with its level, for the coloured dot beside it
        items.append((f"{r['id']}: Critical" + (f" · {worst(r)}" if worst(r) else ""), "crit") if r["status"] == "Critical"
                     else (f"{r['id']}: alert waiting", "crit"))
    for r in watch:
        if r["status"] == "Warning":
            items.append((f"{r['id']}: Warning" + (f" · {worst(r)}" if worst(r) else ""), "warn"))
        else:
            items.append((f"{r['id']}: {'last reading rejected' if r.get('rejected') else 'no decision yet'}", "warn"))
    MAX_LINES = 6                                   # a busy ward stays short: the rest are in the list
    if len(items) > MAX_LINES:
        items = items[:MAX_LINES - 1] + [(f"and {len(items) - MAX_LINES + 1} more in the list", "none")]
    if not items:
        items.append(("Every patient is in the normal range.", "ok"))
    if counts["Offline"]:
        items.append((f"Sensor offline: {', '.join(r['id'] for r in offline) or 'see the list'}", "none"))
    lines = [text for text, _ in items]
    if act:
        level, head = "crit", f"{len(act)} patient{'s need' if len(act) > 1 else ' needs'} action"
    elif watch:
        level, head = "warn", f"{len(watch)} patient{'s' if len(watch) > 1 else ''} to watch"
    else:
        level, head = "ok", "All patients stable"
    first = (act or watch or stable or [None])[0]
    return {"level": level, "headline": head, "lines": lines, "items": [{"text": t, "level": lv} for t, lv in items],
            "need_action": len(act), "focus": first["id"] if first else None,
            "stable": len(stable), "share": (len(stable) / counts["total"]) if counts["total"] else 0}


HISTORY_HOURS = {"0.25": "Last 15 minutes", "1": "Last hour", "6": "Last 6 hours", "12": "Last 12 hours"}
CHART_HOURS = ("1", "6", "12")                       # the trend chart's range buttons (patient page and Ward Overview)
VITAL_TABS = [("heart_rate", "Heart rate"), ("bp", "Blood pressure"), ("spo2", "SpO2"), ("temperature", "Temperature"), ("glucose", "Glucose")]
HISTORY_ROWS = 100                                   # Records shows at most the newest 100 readings that match


def secs_text(seconds):
    """A time span in words: "45 s", "3 min 05 s"."""
    s = max(0, int(seconds))
    return f"{s} s" if s < 60 else f"{s // 60} min {s % 60:02d} s"


def took(start, end):
    """How long between two ISO times, in words ("" if either is missing)."""
    if not start or not end:
        return ""
    return secs_text((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds())


def alert_log(alerts):
    """Records > Alert log: one row per alert with its outcome, and the numbers that show how well alerts are followed up."""
    rows, waits = [], []
    for a in alerts:
        if a.get("acknowledged_at"):
            waits.append((datetime.fromisoformat(a["acknowledged_at"]) - datetime.fromisoformat(a["created_at"])).total_seconds())
            outcome = "acknowledged"
        else:
            outcome = "escalated" if a.get("escalated_at") else "open"
        rows.append({"raised": a["created_at"][:19].replace("T", " "), "pid": a["patient_id"], "why": a.get("reasons") or [],
                     "outcome": outcome, "by": a.get("acknowledged_by_name") or "", "took": took(a["created_at"], a.get("acknowledged_at")),
                     "escalated": (a.get("escalated_at") or "")[11:19], "late": bool(a.get("escalated_at") and a.get("acknowledged_at"))})
    waits.sort()
    median = waits[len(waits) // 2] if waits else None
    return {"rows": rows, "total": len(rows), "acked": len(waits), "escalated": sum(1 for a in alerts if a.get("escalated_at")),
            "open": sum(1 for r in rows if r["outcome"] != "acknowledged"),
            "median": None if median is None else secs_text(median)}


def reading_times(data):
    """Each patient's last reading time, in UTC, to the second (for Records and the CSV export)."""
    return {p["id"]: ((p.get("latest") or {}).get("measured_at") or "")[:19].replace("T", " ") for p in data.get("patients", [])}


def csv_cell(value):
    """A CSV cell that a spreadsheet cannot run as a formula (CSV injection)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def score_band(scored):
    """Colour of the score ring, after the NEWS2 bands: 0, low (1 to 4), medium (5 or 6, or 3 points in one vital) and high (7 or more)."""
    if not scored:
        return None
    total, worst = scored["total"], max(scored["per_vital"].values(), default=0)
    return 3 if total >= 7 else 2 if total >= 5 or worst >= 3 else 1 if total >= 1 else 0


def alert_banner(data):
    """The open alerts on the Ward Overview (R4): one line per open alert, oldest first (it has waited longest),
    with why it was raised and how long is left before it is escalated to the admins."""
    esc_min, out = data.get("escalate_minutes"), []
    for p in data["patients"]:
        for a in p.get("alerts") or []:
            why = [r for r in a.get("reasons") or [] if not r.startswith("Model confidence")][:2]
            left = None if a["escalated"] or esc_min is None else max(0, esc_min * 60 - a["age_s"])
            out.append({"id": a["id"], "pid": p["id"], "why": " · ".join(why) or "Critical readings",
                        "raised": ago_text(a["age_s"]), "age": a["age_s"], "escalated": a["escalated"],
                        "left": left, "left_text": None if left is None else f"{left // 60}:{left % 60:02d}"})
    return sorted(out, key=lambda b: -b["age"])


CHART = {k: _THEME[k] for k in ("bg", "ink", "muted", "grid", "main", "second")}           # from _theme.html, so the chart matches the pages
BAND = {int(k): tuple(v) for k, v in _THEME["band"].items()}     # NEWS2-inspired points 1, 2, 3: colour and strength, as on the board


def shade_bands(ax, name):
    """Colour the background of a panel by the points rule, like the bands on a paper NEWS2 chart."""
    import numpy as np
    from svitals.labels import vital_points
    lo, hi = ax.get_ylim()
    ys = np.linspace(lo, hi, 600)
    pts = vital_points(name, ys, True)
    start = 0
    for i in range(1, len(ys) + 1):
        if i == len(ys) or pts[i] != pts[start]:
            if pts[start] > 0:
                colour, strength = BAND[int(pts[start])]
                ax.axhspan(ys[start], ys[i - 1], color=colour, alpha=strength, zorder=0.6, lw=0)    # a soft tint over the grid
                for edge in (ys[start], ys[i - 1]):
                    if lo < edge < hi:
                        ax.axhline(edge, color=colour, alpha=0.35, lw=0.6, zorder=0.7)            # a faint edge where the zone starts
            start = i
    ax.set_ylim(lo, hi)


def trend(times, values, statuses, slot_s):
    """The trend of one vital: the middle value (median) of each time slot, its lowest and highest value, and the
    worst status in the slot. Raw sensor readings are noisy and, while the simulator runs live, arrive every few
    seconds; drawn one by one they pile up into solid blocks. A silence longer than GAP_SECONDS still breaks the line."""
    if not times:
        return [], [], [], [], []
    start, slots = times[0], {}
    for t, v, st in zip(times, values, statuses):
        if v is not None:
            slots.setdefault(int((t - start).total_seconds() // slot_s), []).append((v, st))
    xs, mid, lo, hi, worst, last, nan = [], [], [], [], [], None, float("nan")
    for k in sorted(slots):
        vals = sorted(v for v, _ in slots[k])
        if last is not None and (k - last) * slot_s > GAP_SECONDS:
            xs.append(start + timedelta(seconds=(last + 1) * slot_s)); mid.append(nan); lo.append(nan); hi.append(nan); worst.append(None)
        n = len(vals)
        xs.append(start + timedelta(seconds=(k + 0.5) * slot_s))
        mid.append(vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2)
        lo.append(vals[0]); hi.append(vals[-1]); last = k
        found = {st for _, st in slots[k]}
        worst.append("Critical" if "Critical" in found else "Warning" if "Warning" in found else None)
    return xs, mid, lo, hi, worst


def period_text(start, end):
    """The time span a chart shows, in UTC: "2 Dec 2026, 16:10 to 22:10 UTC" (both dates if it crosses midnight)."""
    day = lambda t: f"{t.day} {t:%b %Y}"
    if start.date() == end.date():
        return f"{day(start)}, {start:%H:%M} to {end:%H:%M} UTC"
    return f"{day(start)} {start:%H:%M} to {day(end)} {end:%H:%M} UTC"


def draw_panel(ax, main, second, readings, times, alert_times, slot_s, limits, title=True):
    """One vital on one panel: the middle value of every few minutes, its lowest to highest band, Warning and Critical
    dots, the patient's own limits, alert times and the NEWS2-inspired background bands."""
    ax.set_facecolor(CHART["bg"])
    for side, s in ax.spines.items():
        s.set_color(CHART["grid"])
        s.set_visible(side in ("left", "bottom"))        # an open frame: only the two axes
    if title:
        ax.set_title(f"{NAMES[main]} ({UNITS[main]})" if not second else f"{NAMES[main]}: background bands; {NAMES[second]}: lower line ({UNITS[main]})",
                     fontsize=10, loc="left", color=CHART["ink"])
    if not readings:
        ax.text(0.5, 0.5, "no readings in this period", ha="center", va="center", transform=ax.transAxes, color=CHART["muted"])
        return
    if all(r[main] is None for r in readings):
        why = "not monitored: this patient does not have diabetes" if main == "glucose" else "no readings of this vital in this period"
        ax.text(0.5, 0.5, why, ha="center", va="center", transform=ax.transAxes, color=CHART["muted"], fontsize=9.5)
        ax.set_yticks([])
    for name, colour in [(main, CHART["main"]), (second, CHART["second"])]:
        if name is None:
            continue
        xs, mid, lo, hi, worst = trend(times, [r[name] for r in readings], [r["status"] for r in readings], slot_s)
        ax.fill_between(xs, lo, hi, color=colour, alpha=0.12, lw=0, zorder=1)   # soft band: lowest to highest in each slot
        ax.plot(xs, mid, color=colour, lw=1.6, solid_joinstyle="round", solid_capstyle="round", zorder=2)
        for status in ("Warning", "Critical"):                                   # one dot per slot that had such a reading
            px = [x for x, w in zip(xs, worst) if w == status]
            py = [m for m, w in zip(mid, worst) if w == status]
            ax.scatter(px, py, s=18, color=STATUS_COLOUR[status], edgecolors=CHART["bg"], linewidths=0.8, zorder=3)
        for key, style in (("warn_low", ":"), ("warn_high", ":"), ("crit_low", "--"), ("crit_high", "--")):
            lim = limits.get(name, {}).get(key)
            if lim is not None:
                ax.axhline(lim, color=STATUS_COLOUR["Warning"] if key.startswith("warn") else STATUS_COLOUR["Critical"], ls=style, lw=1)
    for when in (alert_times if any(r[main] is not None for r in readings) else []):     # no alert lines on an empty panel
        ax.axvline(when, color=STATUS_COLOUR["Critical"], alpha=0.45, lw=1.2)
    ax.set_xlim(times[0], times[-1])
    if any(r[main] is not None for r in readings):
        lo, hi = ax.get_ylim()
        if hi - lo < MIN_SPAN[main]:
            mid_y = (lo + hi) / 2
            lo, hi = mid_y - MIN_SPAN[main] / 2, mid_y + MIN_SPAN[main] / 2
            if main == "spo2" and hi > 100.5:
                lo, hi = lo - (hi - 100.5), 100.5                                  # SpO2 cannot go above 100%
            ax.set_ylim(lo, hi)
        shade_bands(ax, main)
    ax.grid(axis="y", color=CHART["grid"], lw=0.6)                       # horizontal lines only: easier to read values across
    ax.tick_params(labelsize=8.5, colors=CHART["muted"], length=0, pad=5)


def chart_inputs(readings, alerts):
    times = [datetime.fromisoformat(r["measured_at"]) for r in readings]
    # Only alerts inside the period shown: an old alert must not stretch the time axis and squash the readings.
    alert_times = [t for t in (datetime.fromisoformat(a["measured_at"]) for a in alerts) if readings and times[0] <= t <= times[-1]]
    span_s = (times[-1] - times[0]).total_seconds() if readings else 0
    return times, alert_times, max(120, span_s / 100)   # about 100 points per line: 2-minute slots for 1 hour, about 4 minutes for 6 hours


def png_of(fig, transparent=False):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, facecolor="none" if transparent else CHART["bg"], transparent=transparent)   # sharp on high-resolution screens
    plt.close(fig)
    return buf.getvalue()


def draw_chart(pid, readings, alerts, limits):
    """Trend chart (R8): one small panel per vital sign, with status colours, alert times and the patient's own limits."""
    fig, axes = plt.subplots(3, 2, figsize=(10.5, 7.2), sharex=True, facecolor=CHART["bg"])
    panels = [("heart_rate", None), ("spo2", None), ("systolic_bp", "diastolic_bp"), ("temperature", None), ("glucose", None)]
    times, alert_times, slot_s = chart_inputs(readings, alerts)
    for ax, (main, second) in zip(axes.flat, panels):
        draw_panel(ax, main, second, readings, times, alert_times, slot_s, limits)
    for ax in axes.flat[len(panels):]:
        ax.axis("off")
        ax.set_facecolor(CHART["bg"])
    legend = [Line2D([], [], color=CHART["main"], lw=1.6, label="Middle value of every few minutes"),
              Patch(color=CHART["main"], alpha=0.12, label="Lowest to highest value"),
              Patch(color=BAND[1][0], alpha=0.35, label="NEWS2-inspired points 1 or 2 (background)"),
              Patch(color=BAND[3][0], alpha=0.35, label="NEWS2-inspired points 3 (background)"),
              Line2D([], [], ls="", marker="o", ms=6, color=STATUS_COLOUR["Warning"], label="A Warning reading in those minutes"),
              Line2D([], [], ls="", marker="o", ms=6, color=STATUS_COLOUR["Critical"], label="A Critical reading in those minutes"),
              Line2D([], [], color=STATUS_COLOUR["Critical"], alpha=0.6, lw=1.2, label="Alert raised"),
              Line2D([], [], color=STATUS_COLOUR["Warning"], ls=":", lw=1, label="This patient's warning limit"),
              Line2D([], [], color=STATUS_COLOUR["Critical"], ls="--", lw=1, label="This patient's critical limit")]
    axes.flat[5].legend(handles=legend, loc="center left", frameon=False, fontsize=9, labelcolor=CHART["muted"], handlelength=1.8, borderaxespad=0, labelspacing=0.7)
    if readings:
        axes[2, 0].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axes[1, 1].tick_params(labelbottom=True)          # the panel under it is the legend, so show the times here too
    fig.suptitle(f"Patient {pid}: vital signs" + (f" · {period_text(times[0], times[-1])}" if readings else ""),
                 fontsize=12, fontweight="semibold", x=0.01, ha="left", color=CHART["ink"])
    for ax in (axes[2, 0], axes[1, 1]):
        ax.set_xlabel("Time (UTC)", fontsize=8.5, color=CHART["muted"], labelpad=4)
    fig.tight_layout()
    return png_of(fig)


def draw_one(pid, vital, readings, alerts, limits):
    """The Ward Overview's chart: one vital (the tab chosen), wide and short, drawn by the same panel code as the
    patient page, so both always show the same line, bands, dots, limits and alert times."""
    main, second = ("systolic_bp", "diastolic_bp") if vital == "bp" else (vital, None)
    fig, ax = plt.subplots(figsize=(10.5, 2.3), facecolor=CHART["bg"])
    times, alert_times, slot_s = chart_inputs(readings, alerts)
    draw_panel(ax, main, second, readings, times, alert_times, slot_s, limits, title=False)
    ax.set_facecolor("none")                         # see-through: the chart sits on the page's own glass panel
    if readings:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    unit = UNITS[main] + (" · systolic upper line, diastolic lower line" if second else "")
    ax.set_title(f"{NAMES[main] if not second else 'Blood pressure'} ({unit})" + (f" · {period_text(times[0], times[-1])}" if readings else ""),
                 fontsize=9.5, loc="left", color=CHART["muted"], pad=6)
    fig.tight_layout(pad=0.6)
    return png_of(fig, transparent=True)


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=8000)
