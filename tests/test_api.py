"""R2, R4, R5, R6, R9, R10 and security: the API, tested through Flask's test client with a clock we control.
The IDs T1 to T11 match docs/test-plan.md."""
import sqlite3
from datetime import datetime, timedelta, timezone

from simulator.generator import simulate_cohort, to_messages
from tests.helpers import CRITICAL, DEVICE, NORMAL, PASSWORD, T0, Rig


def count(rig, sql, *args):
    conn = sqlite3.connect(rig.app.config["DATABASE_PATH"])
    try:
        return conn.execute(sql, args).fetchone()[0]
    finally:
        conn.close()


def test_t1_ten_patients_ten_minutes_gives_100_readings():                 # R2
    rig = Rig(n_patients=10)
    messages = to_messages(simulate_cohort(10, 10, seed=5), T0, seed=1)    # includes late arrivals and duplicates
    assert len(messages) > 100
    for m in messages:
        body = {k: v for k, v in m.items() if k != "_arrives"}
        rig.clock["t"] = m["_arrives"]
        assert rig.client.post("/ingest", json=body, headers=DEVICE).status_code == 200
    assert count(rig, "SELECT COUNT(*) FROM readings") == 100


def test_t3_critical_reading_raises_one_alert_with_patient_vitals_and_time():   # R4
    rig = Rig()
    rig.warm_up("P001")
    answer, _ = rig.send("P001", 6, CRITICAL)
    assert answer["status"] == "Critical" and answer["alert_id"]
    khan = rig.login("dr_khan")
    alerts = rig.client.get("/alerts", headers=khan).get_json()
    assert len(alerts) == 1
    a = alerts[0]
    assert a["patient_id"] == "P001" and a["vitals"]["spo2"] == 88 and a["vitals"]["heart_rate"] == 135
    assert a["measured_at"].startswith("2026-11-09T12:06") and a["created_at"]
    assert a["reasons"] and "SpO2" in a["reasons"][0]                                # explained for the clinician
    mail = count(rig, "SELECT COUNT(*) FROM notifications WHERE alert_id = ? AND recipient_id = ? AND body LIKE '%P001%' AND body LIKE '%spo2 88%'",
                 a["id"], a["clinician_id"])
    assert mail == 1                                                                 # the automated message to the clinician


def test_one_alert_per_episode_then_a_new_one_after_recovery():
    rig = Rig()
    rig.warm_up("P001")
    ids = [rig.send("P001", 6 + i, CRITICAL)[0]["alert_id"] for i in range(8)]
    assert [i for i in ids if i] == [ids[0]]                                         # eight Critical readings, one alert
    for i in range(12):                                                              # a real sensor never repeats exactly
        rig.send("P001", 14 + i, {**NORMAL, "heart_rate": 70 + i % 4, "systolic_bp": 118 + i % 5})
    again = rig.send("P001", 30, CRITICAL)[0]["alert_id"]
    assert again and again != ids[0]


def test_t4_clinician_cannot_see_another_clinicians_patient():                    # R5
    rig = Rig()
    rig.warm_up("P001"), rig.warm_up("P002")
    khan, obi = rig.login("dr_khan"), rig.login("dr_obi")
    assert rig.client.get("/patients/P001/readings", headers=khan).status_code == 200
    assert rig.client.get("/patients/P002/readings", headers=khan).status_code == 403
    assert rig.client.get("/patients/P002/alerts", headers=khan).status_code == 403
    assert rig.client.get("/patients/P001/readings", headers=obi).status_code == 403
    assert [p["id"] for p in rig.client.get("/patients", headers=khan).get_json()] == ["P001", "P003", "P005"]
    admin = rig.login("admin")
    assert len(rig.client.get("/patients", headers=admin).get_json()) == 6
    assert count(rig, "SELECT COUNT(*) FROM audit_log WHERE action = 'refused:patient' AND patient_id = 'P002'") >= 1   # refusals are logged


def test_patient_role_sees_only_their_own_data():                                  # R5 (patient view)
    rig = Rig()
    rig.warm_up("P001"), rig.warm_up("P002")
    me = rig.login("patient_p001")
    assert rig.client.get("/patients/P001/readings", headers=me).status_code == 200
    assert rig.client.get("/patients/P002/readings", headers=me).status_code == 403
    assert [p["id"] for p in rig.client.get("/patients", headers=me).get_json()] == ["P001"]
    assert rig.client.get("/alerts", headers=me).status_code == 403
    assert rig.client.put("/patients/P001/thresholds", json={"spo2": {"warn_low": 94}}, headers=me).status_code == 403


def test_no_token_or_a_forged_token_is_refused():
    rig = Rig()
    assert rig.client.get("/patients").status_code == 401
    assert rig.client.get("/patients", headers={"Authorization": "Bearer not-a-real-token"}).status_code == 401
    import jwt
    forged = jwt.encode({"sub": "1", "role": "admin"}, "wrong-secret-wrong-secret-wrong-1234", algorithm="HS256")
    assert rig.client.get("/patients", headers={"Authorization": "Bearer " + forged}).status_code == 401


def test_t5_history_is_returned_in_time_order():                                  # R6
    rig = Rig()
    for m in (0, 1, 2, 4, 5):
        rig.send("P001", m, NORMAL)
    rig.send("P001", 3, NORMAL, arrives_after_s=400)                                  # measured at minute 3, arrives after minute 5
    rig.send("P001", 6, CRITICAL)
    khan = rig.login("dr_khan")
    times = [r["measured_at"] for r in rig.client.get("/patients/P001/readings", headers=khan).get_json()]
    assert len(times) == 7 and times == sorted(times)
    newest = rig.client.get("/patients/P001/readings?newest=3", headers=khan).get_json()            # Records: newest first
    assert [r["measured_at"] for r in newest] == sorted(times, reverse=True)[:3]
    assert [r["status"] for r in rig.client.get("/patients/P001/readings?status=Critical", headers=khan).get_json()] == ["Critical"]
    assert len(rig.client.get("/patients/P001/alerts", headers=khan).get_json()) == 1


def test_t7_a_missing_vital_causes_no_crash_and_no_false_alert():               # R9
    rig = Rig()
    rig.warm_up("P001")
    answer, code = rig.send("P001", 6, {**NORMAL, "spo2": None})
    assert code == 200 and answer["status"] == "Normal" and "missing:spo2" in answer["flags"] and not answer["alert_id"]
    answer, code = rig.send("P001", 7, {"heart_rate": None, "spo2": None, "systolic_bp": None, "temperature": None})
    assert code == 200 and answer["status"] == "NoData" and "sensor_dropout" in answer["flags"] and not answer["alert_id"]
    assert count(rig, "SELECT COUNT(*) FROM alerts") == 0


def test_a_dropout_does_not_hide_a_critical_episode_that_continues():            # R9: no missing alerts either
    rig = Rig()
    rig.warm_up("P001")
    first = rig.send("P001", 6, CRITICAL)[0]["alert_id"]
    for m in (7, 8, 9):
        rig.send("P001", m, {})                                                       # the sensor goes quiet
    assert first and rig.send("P001", 10, CRITICAL)[0]["alert_id"] is None            # same episode: no second alert, no reset


def test_t8_a_reading_five_minutes_late_is_stored_in_order_without_a_second_alert():   # R9
    rig = Rig()
    rig.warm_up("P001")
    for m in (7, 8):
        rig.send("P001", m, CRITICAL)
    late, _ = rig.send("P001", 6, CRITICAL, arrives_after_s=5 * 60 + 150)
    assert "delayed" in late["flags"] and "out_of_order" in late["flags"] and not late["alert_id"]
    assert count(rig, "SELECT COUNT(*) FROM alerts") == 1


def test_t8b_a_late_critical_reading_still_raises_an_alert_if_none_was_raised():   # R9: late is not lost
    rig = Rig()
    rig.warm_up("P001", 8)
    rig.send("P001", 8, NORMAL)
    late, _ = rig.send("P001", 7, CRITICAL, arrives_after_s=300)
    assert late["alert_id"] and "delayed" in late["flags"]


def test_t9_an_impossible_value_is_flagged_as_a_sensor_error_not_critical():     # R9
    rig = Rig()
    rig.warm_up("P001")
    answer, _ = rig.send("P001", 6, {**NORMAL, "heart_rate": 250})
    assert "glitch:heart_rate" in answer["flags"] and answer["status"] != "Critical" and not answer["alert_id"]
    answer, _ = rig.send("P001", 7, {"heart_rate": 999, "spo2": 0, "systolic_bp": -5, "diastolic_bp": 0, "temperature": 0})
    assert answer["status"] == "NoData" and not answer["alert_id"]
    assert count(rig, "SELECT COUNT(*) FROM alerts") == 0


def test_t10_the_same_message_twice_gives_one_reading_and_one_alert():            # R9, idempotency
    rig = Rig()
    rig.warm_up("P001")
    first, _ = rig.send("P001", 6, CRITICAL, message_id="same-id")
    again, code = rig.send("P001", 6, CRITICAL, message_id="same-id")
    assert first["alert_id"] and again["result"] == "duplicate" and code == 200
    assert count(rig, "SELECT COUNT(*) FROM readings WHERE msg_id = 'same-id'") == 1
    assert count(rig, "SELECT COUNT(*) FROM alerts") == 1


def test_a_frozen_sensor_is_flagged_and_does_not_count_as_data():                  # R9
    rig = Rig()
    results = [rig.send("P001", m, NORMAL)[0] for m in range(12)]
    assert "frozen_sensor" in results[-1]["flags"] and results[-1]["status"] == "NoData"
    assert "frozen_sensor" not in results[5]["flags"]


def test_t11_changing_a_threshold_for_one_patient_changes_only_that_patient():    # R10
    rig = Rig()
    for p in ("P001", "P003"):                                                         # both belong to dr_khan
        rig.warm_up(p)
    khan = rig.login("dr_khan")
    body = {"spo2": {"crit_low": 96, "warn_low": 97}}
    assert rig.client.put("/patients/P001/thresholds", json=body, headers=khan).status_code == 200
    slightly_low = {**NORMAL, "spo2": 95}
    a1 = [rig.send("P001", 6 + i, slightly_low)[0] for i in range(2)]
    a3 = [rig.send("P003", 6 + i, slightly_low)[0] for i in range(2)]
    assert a1[-1]["status"] == "Critical" and a1[-1]["alert_id"]                      # P001's own limit
    assert all(r["status"] != "Critical" for r in a3) and not any(r["alert_id"] for r in a3)
    assert rig.client.put("/patients/P002/thresholds", json=body, headers=khan).status_code == 403   # not khan's patient


def test_threshold_input_is_checked():
    rig = Rig()
    khan = rig.login("dr_khan")
    for bad in ({"spo2": {"warn_low": 5}}, {"spo2": {"crit_low": 95, "warn_low": 90}}, {"banana": {"warn_low": 1}},
                {"spo2": {"warn_low": "abc"}}, {}, {"spo2": {"warn_low": True}}):
        assert rig.client.put("/patients/P001/thresholds", json=bad, headers=khan).status_code == 400, bad


def test_device_key_login_and_input_checks():
    rig = Rig()
    ok = {"message_id": "x1", "patient_id": "P001", "measured_at": T0.isoformat(), **NORMAL}
    assert rig.client.post("/ingest", json=ok).status_code == 401
    assert rig.client.post("/ingest", json=ok, headers={"X-Device-Key": "wrong"}).status_code == 401
    assert rig.client.post("/ingest", data="not json", headers=DEVICE).status_code == 400
    assert rig.client.post("/ingest", json={**ok, "measured_at": "yesterday"}, headers=DEVICE).status_code == 400
    assert rig.client.post("/ingest", json={**ok, "message_id": "m" * 200}, headers=DEVICE).status_code == 400
    assert rig.client.post("/ingest", json={**ok, "patient_id": "P999"}, headers=DEVICE).status_code == 404
    assert rig.client.post("/ingest", json={**ok, "patient_id": "P001'; DROP TABLE readings;--"}, headers=DEVICE).status_code == 404
    assert count(rig, "SELECT COUNT(*) FROM patients") == 6                            # the table is still there
    assert rig.client.post("/ingest", json=ok, headers=DEVICE).status_code == 200


def test_passwords_are_stored_hashed_and_logins_lock_out_after_five_failures():
    rig = Rig()
    assert count(rig, "SELECT COUNT(*) FROM users WHERE password_hash = ?", PASSWORD) == 0
    assert count(rig, "SELECT COUNT(*) FROM users WHERE password_hash LIKE 'scrypt:%' OR password_hash LIKE 'pbkdf2:%'") == 4
    for _ in range(5):
        assert rig.client.post("/auth/login", json={"username": "dr_khan", "password": "wrong"}).status_code == 401
    assert rig.client.post("/auth/login", json={"username": "dr_khan", "password": PASSWORD}).status_code == 429   # locked out
    rig.clock["t"] += timedelta(minutes=6)
    assert rig.client.post("/auth/login", json={"username": "dr_khan", "password": PASSWORD}).status_code == 200


def test_acknowledging_and_escalating_unacknowledged_alerts():                       # alarm-fatigue control
    rig = Rig()
    rig.warm_up("P001")
    alert_id = rig.send("P001", 6, CRITICAL)[0]["alert_id"]
    khan, obi = rig.login("dr_khan"), rig.login("dr_obi")
    assert rig.client.post(f"/alerts/{alert_id}/ack", headers=obi).status_code == 403    # not their patient
    rig.clock["t"] += timedelta(minutes=6)
    alerts = rig.client.get("/alerts", headers=khan).get_json()
    assert alerts[0]["escalated_at"] and not alerts[0]["acknowledged_at"]
    assert count(rig, "SELECT COUNT(*) FROM notifications WHERE subject LIKE 'ESCALATED%'") == 1
    assert rig.client.post(f"/alerts/{alert_id}/ack", headers=khan).status_code == 200
    assert rig.client.get("/alerts", headers=khan).get_json()[0]["acknowledged_by_name"] == "dr_khan"   # the alert log names who
    assert rig.client.get("/patients", headers=khan).get_json()[0]["open_alerts"] == 0


def test_sensor_offline_flag_and_audit_log_and_retention():                         # R6, R7
    rig = Rig()
    rig.warm_up("P001")
    admin = rig.login("admin")
    rig.clock["t"] += timedelta(minutes=10)
    row = [p for p in rig.client.get("/patients", headers=admin).get_json() if p["id"] == "P001"][0]
    assert row["sensor_offline"] is True
    log = rig.client.get("/admin/audit", headers=admin).get_json()
    assert any(e["action"] == "login" for e in log) and any(e["action"] == "list:patients" for e in log)
    assert rig.client.get("/admin/audit", headers=rig.login("dr_khan")).status_code == 403
    rig.clock["t"] += timedelta(days=40)
    out = rig.client.post("/admin/purge", json={"days": 30}, headers=admin).get_json()
    assert out["readings_deleted"] == 6 and count(rig, "SELECT COUNT(*) FROM readings") == 0
    assert rig.client.post("/admin/purge", json={"days": 0}, headers=admin).status_code == 400


def test_the_model_can_never_show_a_lower_status_than_the_points_rule(monkeypatch):          # clinical safety floor
    import app.api as api
    rig = Rig()
    monkeypatch.setattr(api, "classify", lambda model, info, feats: ("Normal", {"Normal": 0.97, "Warning": 0.02, "Critical": 0.01}))
    rig.warm_up("P001")
    first, _ = rig.send("P001", 6, CRITICAL)
    second, _ = rig.send("P001", 7, CRITICAL)
    assert first["status"] == second["status"] == "Critical" and second["alert_id"]     # the rule's Critical stands, and alerts
    khan = rig.login("dr_khan")
    alert = rig.client.get("/alerts", headers=khan).get_json()[0]
    assert alert["source"] == "rule" and any("the model said Normal" in r for r in alert["reasons"])
    assert rig.send("P001", 8, NORMAL)[0]["status"] == "Normal"                          # it never raises a normal reading


def test_a_second_acknowledgement_keeps_the_first_person_and_escalation_needs_no_open_page():   # R4, audit accuracy
    rig = Rig()
    rig.warm_up("P001")
    alert_id = rig.send("P001", 6, CRITICAL)[0]["alert_id"]
    rig.send("P001", 12, NORMAL)                                     # 6 minutes later a reading arrives; nobody has a page open
    assert count(rig, "SELECT COUNT(*) FROM alerts WHERE escalated_at IS NOT NULL") == 1
    khan, admin = rig.login("dr_khan"), rig.login("admin")
    assert rig.client.post(f"/alerts/{alert_id}/ack", headers=khan).status_code == 200
    first = rig.client.get("/alerts", headers=khan).get_json()[0]
    rig.clock["t"] += timedelta(minutes=1)
    assert rig.client.post(f"/alerts/{alert_id}/ack", headers=admin).status_code == 200
    again = rig.client.get("/alerts", headers=khan).get_json()[0]
    assert again["acknowledged_by_name"] == "dr_khan" and again["acknowledged_at"] == first["acknowledged_at"]


def test_a_reading_from_a_device_whose_clock_runs_ahead_is_refused_and_harms_nothing():      # R9, clinical safety
    rig = Rig()
    rig.warm_up("P001")
    ahead = {"message_id": "clock-ahead", "patient_id": "P001", "measured_at": (T0 + timedelta(days=365)).isoformat(), **NORMAL}
    r = rig.client.post("/ingest", json=ahead, headers=DEVICE)
    assert r.status_code == 400 and "future" in r.get_json()["error"]
    first, _ = rig.send("P001", 7, CRITICAL)
    second, _ = rig.send("P001", 8, CRITICAL)
    assert "out_of_order" not in first["flags"] and (first["alert_id"] or second["alert_id"])   # alerts still work
    a_few_seconds_ahead = {**ahead, "message_id": "small-skew", "measured_at": (T0 + timedelta(minutes=8, seconds=90)).isoformat()}
    assert rig.client.post("/ingest", json=a_few_seconds_ahead, headers=DEVICE).status_code == 200   # small clock differences are fine


def test_purge_keeps_open_alerts_and_deletes_old_acknowledged_ones_without_crashing():         # R6 (UK GDPR), R4
    rig = Rig()
    rig.warm_up("P001"), rig.warm_up("P003")
    done = rig.send("P001", 6, CRITICAL)[0]["alert_id"]
    still_open = rig.send("P003", 7, CRITICAL)[0]["alert_id"]
    admin = rig.login("admin")
    rig.client.post("/auth/login", json={"username": "dr_khan", "password": "wrong"})           # one failed login to clear later
    assert rig.client.post(f"/alerts/{done}/ack", headers=admin).status_code == 200
    rig.clock["t"] += timedelta(days=40)
    admin = rig.login("admin")
    assert rig.client.post("/admin/purge", json={"days": True}, headers=admin).status_code == 400
    out = rig.client.post("/admin/purge", json={"days": 30}, headers=admin)
    assert out.status_code == 200 and out.get_json()["alerts_deleted"] == 1
    assert [a["id"] for a in rig.client.get("/alerts", headers=admin).get_json()] == [still_open]   # nobody answered it: kept
    assert count(rig, "SELECT COUNT(*) FROM notifications WHERE alert_id = ?", done) == 0
    assert count(rig, "SELECT COUNT(*) FROM readings WHERE id = (SELECT reading_id FROM alerts WHERE id = ?)", still_open) == 1
    assert count(rig, "SELECT COUNT(*) FROM login_attempts") == 0


def test_bad_query_values_get_a_clear_400_not_a_server_error():                               # robustness
    rig = Rig()
    rig.warm_up("P001")
    khan = rig.login("dr_khan")
    for query in ("hours=abc", "hours=nan", "hours=0", "until=yesterday"):
        r = rig.client.get(f"/patients/P001/readings?{query}", headers=khan)
        assert r.status_code == 400 and "error" in r.get_json(), query
    assert rig.client.get("/patients/P001/readings?hours=1000", headers=khan).status_code == 200      # capped at 72 hours


def test_placeholder_keys_and_passwords_are_refused_and_the_api_sends_safe_headers():          # R7, security
    import tempfile, pytest
    from app.api import create_app
    from app.seed import seed
    with tempfile.TemporaryDirectory() as tmp:
        for keys in ({"SECRET_KEY": "change-me-long-random-text", "DEVICE_KEY": "x" * 40},
                     {"SECRET_KEY": "k" * 40, "DEVICE_KEY": "change-me-another-long-random-text"}, {"SECRET_KEY": "", "DEVICE_KEY": "x" * 40}):
            with pytest.raises(RuntimeError):
                create_app({"DATABASE_PATH": f"{tmp}/a.db", **keys})
        with pytest.raises(RuntimeError):
            seed(f"{tmp}/b.db", "data/sim_patients.csv", password="change-me-please", n_patients=2)
    r = Rig().client.get("/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff" and r.headers["Cache-Control"] == "no-store"
