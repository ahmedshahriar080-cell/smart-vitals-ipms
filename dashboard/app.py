"""The clinician and admin dashboard (R5, R8, R10). Run: gunicorn "dashboard.app:create_app()"  or  python -m dashboard.app"""
import hmac
import io
import os
import secrets
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import requests
from flask import Flask, abort, flash, make_response, redirect, render_template, request, session, url_for

from svitals.vitals import NAMES, UNITS, VITALS

GAP_SECONDS = 10 * 60          # a silence longer than this is drawn as a gap in the trend line
STATUS_COLOUR = {"Normal": "#2e8b57", "Warning": "#e69f00", "Critical": "#d1342f", "NoData": "#8a8f98"}


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(API_URL=os.environ.get("API_URL", "http://127.0.0.1:5000"), SECRET_KEY=os.environ.get("SECRET_KEY", ""),
                      REFRESH_SECONDS=int(os.environ.get("REFRESH_SECONDS", "15")), SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax")
    app.config.update(config or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY must be set (see .env.example).")

    def api(method, path, **kw):
        """Call the API as the logged-in user. Returns (status code, json)."""
        headers = {"Authorization": "Bearer " + session.get("token", "")}
        try:
            r = requests.request(method, app.config["API_URL"] + path, headers=headers, timeout=10, **kw)
        except requests.RequestException:
            abort(502, "The API cannot be reached")
        try:
            return r.status_code, r.json()
        except ValueError:
            return r.status_code, {}

    def need_login():
        return redirect(url_for("login"))

    def csrf_ok():
        return hmac.compare_digest(request.form.get("csrf", ""), session.get("csrf", "x"))

    @app.context_processor
    def inject():
        session.setdefault("csrf", secrets.token_hex(16))
        return {"csrf": session["csrf"], "user": session.get("name"), "role": session.get("role"), "colour": STATUS_COLOUR,
                "refresh": app.config["REFRESH_SECONDS"], "NAMES": NAMES, "UNITS": UNITS, "VITALS": VITALS}

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            if not csrf_ok():
                abort(400, "bad form token")
            r = requests.post(app.config["API_URL"] + "/auth/login", json={"username": request.form.get("username", ""),
                                                                           "password": request.form.get("password", "")}, timeout=10)
            if r.status_code == 200:
                data = r.json()
                session.clear()
                session.update(token=data["token"], name=data["name"], role=data["role"], csrf=secrets.token_hex(16))
                return redirect(url_for("home"))
            flash(r.json().get("error", "login failed"), "error")
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        if csrf_ok():
            session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    def home():
        if "token" not in session:
            return need_login()
        code, patients = api("GET", "/patients")
        if code == 401:
            session.clear()
            return need_login()
        counts = {s: sum(1 for p in patients if p["last_status"] == s) for s in ("Critical", "Warning", "Normal")}
        counts["Offline"] = sum(1 for p in patients if p["sensor_offline"])
        patients.sort(key=lambda p: (-["Normal", "Warning", "Critical"].index(p["last_status"]) if p["last_status"] in ("Normal", "Warning", "Critical") else 0, p["id"]))
        return render_template("home.html", patients=patients, counts=counts)

    @app.get("/patient/<pid>")
    def patient(pid):
        if "token" not in session:
            return need_login()
        hours = request.args.get("hours", "6")
        code, readings = api("GET", f"/patients/{pid}/readings", params={"hours": hours})
        if code in (403, 404):
            abort(code, "You may not see this patient" if code == 403 else "No such patient")
        _, alerts = api("GET", f"/patients/{pid}/alerts")
        _, patients = api("GET", "/patients")
        info = next((p for p in patients if p["id"] == pid), {"id": pid})
        limits = api("GET", f"/patients/{pid}/thresholds")[1] if session["role"] != "patient" else {}
        last = readings[-1] if readings else None
        flagged = [r for r in readings if r["flags"]][-8:][::-1]
        return render_template("patient.html", pid=pid, info=info, readings=readings, alerts=alerts[::-1], limits=limits, last=last,
                               flagged=flagged, hours=hours)

    @app.get("/chart/<pid>.png")
    def chart(pid):
        if "token" not in session:
            abort(401)
        hours = request.args.get("hours", "6")
        code, readings = api("GET", f"/patients/{pid}/readings", params={"hours": hours})
        if code != 200:
            abort(code)
        alerts = api("GET", f"/patients/{pid}/alerts")[1]
        limits = api("GET", f"/patients/{pid}/thresholds")[1] if session["role"] != "patient" else {}
        png = draw_chart(pid, readings, alerts, limits)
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
        return redirect(request.form.get("back") or url_for("alerts"))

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


def draw_chart(pid, readings, alerts, limits):
    """Trend chart (R8): one small panel per vital sign, with status colours, alert times and the patient's own limits."""
    fig, axes = plt.subplots(3, 2, figsize=(10.5, 7.2), sharex=True)
    panels = [("heart_rate", None), ("spo2", None), ("systolic_bp", "diastolic_bp"), ("temperature", None), ("glucose", None)]
    times = [datetime.fromisoformat(r["measured_at"]) for r in readings]
    # Only alerts inside the period shown: an old alert must not stretch the time axis and squash the readings.
    alert_times = [t for t in (datetime.fromisoformat(a["measured_at"]) for a in alerts) if readings and times[0] <= t <= times[-1]]
    for ax, (main, second) in zip(axes.flat, panels):
        ax.set_title(f"{NAMES[main]}" + (f" and {NAMES[second].lower()}" if second else "") + f" ({UNITS[main]})", fontsize=9, loc="left")
        if not readings:
            ax.text(0.5, 0.5, "no readings in this period", ha="center", va="center", transform=ax.transAxes, color="#777")
            continue
        for name, colour in [(main, "#1f3a5f"), (second, "#7a8ea6")]:
            if name is None:
                continue
            xs, ys, last = [], [], None
            for t, r in zip(times, readings):
                if r[name] is None:
                    continue
                if last is not None and (t - last).total_seconds() > GAP_SECONDS:
                    xs.append(t); ys.append(float("nan"))          # break the line where the sensor was silent
                xs.append(t); ys.append(r[name]); last = t
            ax.plot(xs, ys, color=colour, lw=1.1)
            for status in ("Warning", "Critical"):
                px = [t for t, r in zip(times, readings) if r[name] is not None and r["status"] == status]
                py = [r[name] for r in readings if r[name] is not None and r["status"] == status]
                ax.scatter(px, py, s=14, color=STATUS_COLOUR[status], zorder=3)
            for key, style in (("warn_low", ":"), ("warn_high", ":"), ("crit_low", "--"), ("crit_high", "--")):
                lim = limits.get(name, {}).get(key)
                if lim is not None:
                    ax.axhline(lim, color="#e69f00" if key.startswith("warn") else "#d1342f", ls=style, lw=1)
        for when in alert_times:
            ax.axvline(when, color="#d1342f", alpha=0.35, lw=2)
        ax.set_xlim(times[0], times[-1])
        ax.grid(alpha=0.25)
        ax.tick_params(labelsize=8)
    for ax in axes.flat[len(panels):]:
        ax.axis("off")
    axes.flat[5].text(0.02, 0.6, "Orange dots: Warning\nRed dots: Critical\nRed bands: alert raised\nDotted / dashed lines: this\npatient's warning / critical limits",
                      fontsize=9, va="center", transform=axes.flat[5].transAxes, color="#333")
    axes[2, 0].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axes[1, 1].tick_params(labelbottom=True)          # the panel under it is the legend, so show the times here too
    fig.suptitle(f"Patient {pid}: vital signs", fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    return buf.getvalue()


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=8000)
