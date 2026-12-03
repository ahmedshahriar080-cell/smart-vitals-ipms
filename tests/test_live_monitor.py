"""R2, R4, R5, R8: the live monitor and the notifications panel, in the API and the dashboard."""
import re
import threading
from datetime import datetime, timedelta, timezone

from werkzeug.serving import make_server

from dashboard.app import create_app as create_dashboard
from tests.helpers import CRITICAL, PASSWORD, Rig


def rig_with_data():
    rig = Rig()
    for p in ("P001", "P002", "P003"):
        rig.warm_up(p, 8)
    rig.send("P001", 8, CRITICAL), rig.send("P001", 9, CRITICAL)          # two in a row: one alert for dr_khan
    return rig


def test_monitor_gives_each_clinician_only_their_own_patients_with_recent_readings():
    rig = rig_with_data()
    data = rig.client.get("/monitor", headers=rig.login("dr_khan")).get_json()
    ids = {p["id"] for p in data["patients"]}
    assert ids == {"P001", "P003", "P005"}                                   # dr_khan's patients only
    p1 = next(p for p in data["patients"] if p["id"] == "P001")
    assert p1["latest"]["status"] == "Critical" and len(p1["hr"]) == len(p1["hr_age_s"]) == 10 and p1["open_alerts"] == 1
    obi = {p["id"] for p in rig.client.get("/monitor", headers=rig.login("dr_obi")).get_json()["patients"]}
    assert "P001" not in obi and "P002" in obi
    assert len(rig.client.get("/monitor", headers=rig.login("admin")).get_json()["patients"]) == 6


def test_monitor_is_refused_without_login_for_the_patient_role_and_for_bad_input():
    rig = rig_with_data()
    assert rig.client.get("/monitor").status_code == 401
    assert rig.client.get("/monitor", headers=rig.login("patient_p001")).status_code == 403
    assert rig.client.get("/monitor?minutes=lots", headers=rig.login("dr_khan")).status_code == 400


def test_monitor_views_are_logged_but_not_on_every_refresh():
    rig = rig_with_data()
    khan = rig.login("dr_khan")
    for _ in range(5):
        rig.client.get("/monitor", headers=khan)
    log = rig.client.get("/admin/audit", headers=rig.login("admin")).get_json()
    assert sum(1 for e in log if e["action"] == "view:monitor") == 1


def test_each_clinician_sees_only_their_own_notifications():
    rig = rig_with_data()
    khan = rig.client.get("/notifications", headers=rig.login("dr_khan")).get_json()
    assert khan["unread"] == 1 and khan["items"][0]["patient_id"] == "P001" and khan["items"][0]["subject"].startswith("CRITICAL")
    assert khan["open_alerts"] == 1                                          # the sidebar count: the same alert, still open
    assert rig.client.get("/notifications", headers=rig.login("dr_obi")).get_json() == {"unread": 0, "open_alerts": 0, "items": []}
    assert rig.client.get("/notifications", headers=rig.login("admin")).get_json()["open_alerts"] == 1   # admins see the whole ward
    assert rig.client.get("/notifications", headers=rig.login("patient_p001")).status_code == 403
    alert_id = khan["items"][0]["alert_id"]
    rig.client.post(f"/alerts/{alert_id}/ack", headers=rig.login("dr_khan"))
    after = rig.client.get("/notifications", headers=rig.login("dr_khan")).get_json()
    assert after["unread"] == 0 and after["open_alerts"] == 0


def test_dashboard_ward_board_updates_live_and_shows_notifications():
    rig = rig_with_data()
    server = make_server("127.0.0.1", 0, rig.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        dash = create_dashboard({"API_URL": f"http://127.0.0.1:{server.server_port}", "SECRET_KEY": "d" * 40}).test_client()
        assert dash.get("/monitor").status_code == 302 and dash.get("/monitor/data").status_code == 401
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', dash.get("/login").get_data(as_text=True)).group(1)
        dash.post("/login", data={"username": "dr_khan", "password": PASSWORD, "csrf": csrf})
        assert dash.get("/monitor").status_code == 302                              # old address: now the Ward Overview itself
        home = dash.get("/").get_data(as_text=True)
        assert "Ward Overview" in home and "Notifications" in home and "CRITICAL: patient P001" in home
        assert 'class="vt vk-heart_rate p' in home and 'pick ln-act' in home and "The ward at a glance" in home and "Open alerts" in home   # vitals coloured by points, a dot per lane
        data = dash.get("/monitor/data").get_json()
        assert {p["id"] for p in data["patients"]} == {"P001", "P003", "P005"} and "P001" in data["html"] and "P002" not in data["html"]
        listed = dash.get("/monitor/data?view=list").get_json()["html"]                 # the Patient List updates live too
        assert listed.count('<a class="prow') == 3 and "P002" not in listed
    finally:
        server.shutdown()


def test_monitor_lists_open_alerts_for_the_banner_and_escalates_them_on_time():          # R4, alarm-fatigue control
    rig = rig_with_data()
    khan = rig.login("dr_khan")
    p1 = lambda: next(p for p in rig.client.get("/monitor", headers=khan).get_json()["patients"] if p["id"] == "P001")
    data = rig.client.get("/monitor", headers=khan).get_json()
    assert data["escalate_minutes"] == 5
    alert = p1()["alerts"][0]
    assert len(p1()["alerts"]) == 1 and not alert["escalated"] and any("points" in r for r in alert["reasons"])
    rig.clock["t"] += timedelta(minutes=6)
    assert p1()["alerts"][0]["escalated"]                        # the open board escalates it on time: nobody had to open /alerts
    rig.client.post(f"/alerts/{alert['id']}/ack", headers=khan)
    assert p1()["alerts"] == [] and p1()["open_alerts"] == 0


def test_dashboard_alert_banner_can_acknowledge_and_only_returns_to_this_site():          # R4, security
    rig = rig_with_data()
    server = make_server("127.0.0.1", 0, rig.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        dash = create_dashboard({"API_URL": f"http://127.0.0.1:{server.server_port}", "SECRET_KEY": "d" * 40}).test_client()
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', dash.get("/login").get_data(as_text=True)).group(1)
        dash.post("/login", data={"username": "dr_khan", "password": PASSWORD, "csrf": csrf})
        home = dash.get("/").get_data(as_text=True)
        assert 'class="al-row' in home and "escalates in" in home and "(3 points)" in home and ">Acknowledge</button>" in home
        alert_id = re.search(r'action="/ack/(\d+)"', home).group(1)
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', home).group(1)                      # a new form token after login
        assert 'class="al-row' in dash.get("/monitor/data").get_json()["html"]                       # the live update keeps the open alerts
        for evil in ("https://evil.example/", "//evil.example/", "/\\evil.example/"):           # never sent to another website
            r = dash.post(f"/ack/{alert_id}", data={"csrf": csrf, "back": evil})
            assert r.status_code == 302 and r.headers["Location"].endswith("/alerts")
        r = dash.post(f"/ack/{alert_id}", data={"csrf": csrf, "back": "/"})
        assert r.headers["Location"].endswith("/")
        home = dash.get("/").get_data(as_text=True)
        assert 'class="al-row' not in home and "No open alerts" in home
        dash.post("/logout", data={"csrf": csrf})
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', dash.get("/login").get_data(as_text=True)).group(1)
        dash.post("/login", data={"username": "patient_p001", "password": PASSWORD, "csrf": csrf})
        mine = dash.get("/").get_data(as_text=True)
        assert "needs a clinician" not in mine and "No open alerts" not in mine         # patients do not get the alert banner
    finally:
        server.shutdown()


def test_ward_board_puts_each_patient_in_the_right_lane():                                  # R4, R8
    from dashboard.app import build_board
    at = "2026-11-09T12:00:00+00:00"
    def patient(pid, status, alerts=0, offline=False, **vitals):
        latest = {"measured_at": at, "status": status, "p_critical": 0.5, **dict(NORMAL_VITALS, **vitals)}
        return {"id": pid, "risk_level": 1, "diabetic": False, "conditions": "", "sensor_offline": offline, "open_alerts": alerts,
                "latest": latest, "hr": [72, 74], "hr_age_s": [60, 0], "alerts": []}
    NORMAL_VITALS = dict(heart_rate=72, spo2=97, systolic_bp=120, diastolic_bp=78, temperature=36.7, glucose=None)
    board = build_board({"at": at, "escalate_minutes": 5, "patients": [
        patient("P1", "Critical", heart_rate=135, spo2=88), patient("P2", "Warning"), patient("P3", "Normal", alerts=1),
        patient("P4", "Normal"), patient("P5", "Normal", offline=True), patient("P6", None)]})
    lanes = {lane["key"]: [r["id"] for r in lane["rows"]] for lane in board["lanes"]}
    assert lanes == {"act": ["P1", "P3"], "watch": ["P2", "P6"], "stable": ["P4"]}        # an unacknowledged alert means Act now
    assert [r["id"] for r in board["offline"]] == ["P5"]                                      # offline and nothing wrong: tucked away
    p1 = board["lanes"][0]["rows"][0]
    assert p1["ring"] == 2 and {c["key"]: c["points"] for c in p1["cells"]}["spo2"] == 3     # a 3-point vital makes the ring amber
    assert dict((name, n) for name, n, _ in board["pulse"]) == {"Critical": 1, "Warning": 1, "Normal": 2, "No reading": 1, "Offline": 1}
    sm = board["summary"]                                                                    # the ward summary is written by fixed rules
    assert sm["level"] == "crit" and sm["headline"] == "2 patients need action" and sm["focus"] == "P1"
    assert sm["lines"] == ["P1: Critical · heart rate\u00a0135\u00a0bpm", "P3: alert waiting", "P2: Warning",
                           "P6: last reading rejected", "Sensor offline: P5"]               # everyone who needs action or watching


def test_live_patient_page_new_alert_pop_up_data_and_small_stable_cards():                  # R4, R5, R8
    rig = rig_with_data()
    khan = rig.login("dr_khan")
    assert [p["id"] for p in rig.client.get("/monitor?patient=P001", headers=khan).get_json()["patients"]] == ["P001"]
    assert rig.client.get("/monitor?patient=P002", headers=khan).get_json()["patients"] == []        # another clinician's patient: nothing
    server = make_server("127.0.0.1", 0, rig.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        dash = create_dashboard({"API_URL": f"http://127.0.0.1:{server.server_port}", "SECRET_KEY": "d" * 40}).test_client()
        assert dash.get("/patient/P001/data").status_code == 401                                         # not logged in
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', dash.get("/login").get_data(as_text=True)).group(1)
        dash.post("/login", data={"username": "dr_khan", "password": PASSWORD, "csrf": csrf})
        assert 'id="liveStrip"' in dash.get("/patient/P001").get_data(as_text=True)
        live = dash.get("/patient/P001/data").get_json()
        assert "Heart rate" in live["strip"] and "Critical" in live["pill"] and live["status"] == "Critical"
        assert dash.get("/patient/P002/data").status_code == 403                                         # not my patient
        data = dash.get("/monitor/data").get_json()
        assert [a["pid"] for a in data["alerts"]] == ["P001"] and "points" in data["alerts"][0]["why"]   # what the pop-up shows
        home = dash.get("/").get_data(as_text=True)
        listed = dash.get("/patients").get_data(as_text=True)
        assert 'id="toasts"' in home and 'class="prow' in listed                                       # pop-up area; the Patient List: one card per patient
        rows = re.findall(r'<a class="prow.*?</a>', listed, re.S)
        assert rows and all(r.count('class="pv ') == 5 and 'class="pill s-' in r and 'Score' in r for r in rows)   # every card: the decision, the score, the same 5 vitals
        assert all(f"{name}</span><b>" in listed for name in ("HR", "SpO2", "BP", "Temp", "Glu"))               # every vital is named on its tile
        assert all(f"<i>{u}</i>" in listed for u in ("bpm", "%", "mmHg", "°C", "mg/dL"))                        # and has its unit under the number
        home_csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', home).group(1)
        dash.post("/logout", data={"csrf": home_csrf})
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', dash.get("/login").get_data(as_text=True)).group(1)
        dash.post("/login", data={"username": "patient_p001", "password": PASSWORD, "csrf": csrf})
        assert dash.get("/patient/P001/data").status_code == 403                                         # the patient role has no live feed
    finally:
        server.shutdown()


def test_a_missing_vital_marks_the_score_as_partial_and_the_chart_names_its_period_in_utc():   # clinical reliability, R8
    from dashboard.app import build_board, period_text
    at = "2026-11-09T12:00:00+00:00"
    latest = {"measured_at": at, "status": "Normal", "p_critical": 0.01, "heart_rate": None, "spo2": 97, "systolic_bp": 120,
              "diastolic_bp": 78, "temperature": 36.7, "glucose": None}
    row = build_board({"at": at, "escalate_minutes": 5, "patients": [
        {"id": "P1", "risk_level": 1, "diabetic": False, "conditions": "", "sensor_offline": False, "open_alerts": 0,
         "latest": latest, "hr": [], "hr_age_s": [], "alerts": []}]})["rows"][0]
    assert row["missing"] == ["heart rate"] and row["score"] == 0          # 0 points only because heart rate is unknown
    t = lambda h, d=9: datetime(2026, 11, d, h, 5, tzinfo=timezone.utc)
    assert period_text(t(6), t(12)) == "9 Nov 2026, 06:05 to 12:05 UTC"
    assert period_text(t(22), t(4, 10)) == "9 Nov 2026 22:05 to 10 Nov 2026 04:05 UTC"


def test_ward_overview_shows_one_selected_patient_from_their_own_data():                    # R8, R5
    rig = rig_with_data()
    khan = rig.login("dr_khan")
    api = {p["id"]: p for p in rig.client.get("/monitor", headers=khan).get_json()["patients"]}
    server = make_server("127.0.0.1", 0, rig.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        dash = create_dashboard({"API_URL": f"http://127.0.0.1:{server.server_port}", "SECRET_KEY": "d" * 40}).test_client()
        csrf = re.search(r'name="csrf" value="([0-9a-f]+)"', dash.get("/login").get_data(as_text=True)).group(1)
        dash.post("/login", data={"username": "dr_khan", "password": PASSWORD, "csrf": csrf})
        home = dash.get("/").get_data(as_text=True)
        assert home.count('<section class="pview') == 1 and 'data-pid="P001"' in home        # one patient: by default the most urgent (P001 has an alert)
        assert re.findall(r'data-pick="(P\d+)"', home.split('class="pills"')[1].split("</nav>")[0]) == ["P001", "P003", "P005"]
        for pid in ("P001", "P003", "P005"):
            html = dash.get(f"/monitor/data?p={pid}").get_json()["html"]                    # a click asks for this, without a reload
            panel = html.split('<section class="pview')[1].split("</section>")[0]
            assert f'data-pid="{pid}"' in panel and f"/chart/{pid}.png?vital=heart_rate" in panel
            hr = (api[pid]["latest"] or {}).get("heart_rate")                                  # a patient with no readings yet shows "–"
            assert f"<b>{'–' if hr is None else f'{hr:.0f}'}</b>" in panel                   # the reading shown is this patient's latest
            assert (">Glucose</a>" in panel) == api[pid]["diabetic"]                          # the glucose tab only where glucose is monitored
        other = dash.get("/?p=P002").get_data(as_text=True)                                   # another clinician's patient: never shown
        assert "P002" not in other and 'data-pid="P001"' in other
        html = dash.get("/monitor/data?p=P003&v=bp&h=1").get_json()["html"]
        assert 'data-key="P003|bp|1"' in html and "/chart/P003.png?vital=bp&amp;hours=1" in html
        assert 'data-key="P001|heart_rate|6"' in dash.get("/?p=P001&v=glucose").get_data(as_text=True)   # no glucose for P001: heart rate instead
        png = dash.get("/chart/P003.png?vital=bp&hours=6")
        assert png.status_code == 200 and png.data[:4] == b"\x89PNG"
        assert dash.get("/chart/P002.png?vital=heart_rate").status_code == 403
    finally:
        server.shutdown()
