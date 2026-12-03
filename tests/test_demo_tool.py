"""The live-demo helper (tools/demo.py): through the real API, a Critical deterioration raises one alert, and a silent
SpO2 sensor raises no false alert (R4, R9)."""
import threading
from datetime import datetime, timezone

from werkzeug.serving import make_server

from tests.helpers import Rig
from tools import demo


def test_demo_tool_raises_one_alert_on_cue_and_no_false_alert_on_a_dropout():
    rig = Rig()
    rig.warm_up("P001", 8), rig.warm_up("P003", 8)
    rig.clock["t"] = datetime.now(timezone.utc)          # the demo tool stamps readings with the real time
    server = make_server("127.0.0.1", 0, rig.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    api = f"http://127.0.0.1:{server.server_port}"
    try:
        first = demo.critical(api, "test-device-key", "P001")
        assert first["alert_id"] and "Critical" in first["statuses"]                 # the alert happens on cue
        again = demo.critical(api, "test-device-key", "P001")
        assert again["alert_id"] is None                                              # one alert per episode (ADR 3)
        drop = demo.dropout(api, "test-device-key", "P003")
        assert drop["alert_id"] is None and any("spo2" in f for f in drop["flags"])   # no false alert; the gap is flagged
        khan = rig.login("dr_khan")
        alerts = rig.client.get("/patients/P001/alerts", headers=khan).get_json()
        assert len(alerts) == 1 and alerts[0]["acknowledged_at"] is None              # it reached dr_khan's alerts
    finally:
        server.shutdown()
