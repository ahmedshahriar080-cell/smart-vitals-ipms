"""R5, R8, R10: the dashboard, against a live API running in a background thread."""
import re
import threading

from werkzeug.serving import make_server

from dashboard.app import create_app as create_dashboard
from tests.helpers import CRITICAL, NORMAL, PASSWORD, Rig


class Live:
    def __init__(self):
        self.rig = Rig()
        self.rig.warm_up("P001", 8), self.rig.warm_up("P002", 8)
        self.rig.send("P001", 8, CRITICAL)
        self.server = make_server("127.0.0.1", 0, self.rig.app, threaded=True)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.dash = create_dashboard({"API_URL": f"http://127.0.0.1:{self.server.server_port}", "SECRET_KEY": "d" * 40}).test_client()

    def csrf(self, path="/login"):
        return re.search(r'name="csrf" value="([0-9a-f]+)"', self.dash.get(path).get_data(as_text=True)).group(1)

    def login(self, user, password=PASSWORD):
        return self.dash.post("/login", data={"username": user, "password": password, "csrf": self.csrf()})

    def stop(self):
        self.server.shutdown()


def test_t6_dashboard_requires_login_and_shows_the_clinicians_patients_and_trend_chart():   # R8
    live = Live()
    try:
        assert live.dash.get("/").status_code == 302 and "/login" in live.dash.get("/").headers["Location"]
        assert live.login("dr_khan", "wrong").status_code == 200                       # stays on the login page
        assert live.login("dr_khan").status_code == 302
        home = live.dash.get("/").get_data(as_text=True)
        assert "P001" in home and "P003" in home and "P002" not in home               # only dr_khan's patients
        page = live.dash.get("/patient/P001").get_data(as_text=True)
        assert "Vitals trend" in page and "Health status" in page and "/chart/P001.png" in page and "Alert limits" in page and "SpO2" in page
        png = live.dash.get("/chart/P001.png?hours=6")
        assert png.status_code == 200 and png.headers["Content-Type"] == "image/png" and png.data[:8] == b"\x89PNG\r\n\x1a\n"
    finally:
        live.stop()


def test_t4_dashboard_refuses_another_clinicians_patient_and_their_chart():       # R5
    live = Live()
    try:
        live.login("dr_khan")
        assert live.dash.get("/patient/P002").status_code == 403
        assert live.dash.get("/chart/P002.png").status_code == 403
        assert live.dash.get("/admin").status_code == 403
        export = live.dash.get("/export.csv")                                            # quick action: the same rules as the board
        rows = export.get_data(as_text=True).splitlines()
        assert export.status_code == 200 and export.headers["Content-Type"].startswith("text/csv") and "attachment" in export.headers["Content-Disposition"]
        assert rows[0].startswith("patient,risk,age") and any(r.startswith("P001,") for r in rows) and not any(r.startswith("P002,") for r in rows)
        records, settings = live.dash.get("/records").get_data(as_text=True), live.dash.get("/settings").get_data(as_text=True)
        assert "P001" in records and "P002" not in records and "Export CSV" in records                # sidebar pages: my patients only
        assert "Vitals history" in records and "Time to acknowledge" in live.dash.get("/records?view=alerts").get_data(as_text=True)
        home = live.dash.get("/").get_data(as_text=True)                                         # pop-ups: Settings and How it works
        listed = live.dash.get("/patients").get_data(as_text=True)                              # the Patient List: my patients only
        assert 'id="setDlg"' in home and "Refresh interval" in home and 'id="howDlg"' in home and "How to read a card" in listed
        assert "P001" in listed and "P002" not in listed
        assert "P001" in settings and "P002" not in settings and "Alert limits" in settings
        from dashboard.app import csv_cell
        assert csv_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)" and csv_cell("P001") == "P001"       # no spreadsheet formulas
        live.dash.post("/logout", data={"csrf": live.csrf("/")})
        live.login("patient_p001")
        assert all(live.dash.get(page).status_code == 403 for page in ("/export.csv", "/records", "/settings"))
    finally:
        live.stop()


def test_forms_need_the_form_token_and_thresholds_can_be_set_from_the_dashboard():   # R10, security
    live = Live()
    try:
        live.login("dr_khan")
        assert live.dash.post("/ack/1", data={}).status_code == 400                     # no token: refused
        assert live.dash.post("/thresholds/P001", data={"csrf": "wrong"}).status_code == 400
        token = live.csrf("/patient/P001")
        r = live.dash.post("/thresholds/P001", data={"csrf": token, "spo2.crit_low": "93", "spo2.warn_low": "95"})
        assert r.status_code == 302
        assert 'value="93.0"' in live.dash.get("/patient/P001").get_data(as_text=True)
        assert live.dash.post("/ack/1", data={"csrf": token, "back": "/alerts"}).status_code == 302
        assert "acknowledged" in live.dash.get("/alerts").get_data(as_text=True)
    finally:
        live.stop()


def test_admin_sees_the_audit_log_and_every_patient():
    live = Live()
    try:
        live.login("admin")
        home = live.dash.get("/").get_data(as_text=True)
        assert all(p in home for p in ("P001", "P002", "P006"))
        assert "refused" in live.dash.get("/admin").get_data(as_text=True) or "login" in live.dash.get("/admin").get_data(as_text=True)
    finally:
        live.stop()


def test_sign_in_page_checks_fields_and_keeps_the_username_after_a_wrong_password():   # R5, accessibility
    live = Live()
    try:
        page = live.dash.get("/login").get_data(as_text=True)
        assert 'aria-describedby="username-msg"' in page and 'aria-describedby="password-msg caps-msg"' in page
        assert 'autocomplete="current-password"' in page and 'id="eye"' in page and "Enter your username." in page
        assert "Demo access" in page and PASSWORD not in page                                     # the demo note names accounts, never the password
        again = live.login("dr_khan", "wrong").get_data(as_text=True)
        assert 'value="dr_khan"' in again and "wrong username or password" in again     # the username is kept; the password never is
        assert 'value="wrong"' not in again
        evil = live.login('"><script>alert(1)</script>', "wrong").get_data(as_text=True)
        assert "<script>alert(1)</script>" not in evil                                    # what was typed is escaped, never run
    finally:
        live.stop()


def test_pages_cannot_be_framed_by_another_site_and_a_bad_chart_range_is_ignored():           # security, R8
    import pytest
    live = Live()
    try:
        h = live.dash.get("/login").headers
        assert h["X-Frame-Options"] == "DENY" and "frame-ancestors 'none'" in h["Content-Security-Policy"]
        assert h["X-Content-Type-Options"] == "nosniff" and h["Cache-Control"] == "no-store"
        live.login("dr_khan")
        png = live.dash.get("/chart/P001.png?hours=abc")                 # falls back to 6 hours instead of failing
        assert png.status_code == 200 and png.data[:4] == b"\x89PNG"
        with pytest.raises(RuntimeError):
            create_dashboard({"API_URL": "http://127.0.0.1:1", "SECRET_KEY": "change-me-long-random-text"})
    finally:
        live.stop()
