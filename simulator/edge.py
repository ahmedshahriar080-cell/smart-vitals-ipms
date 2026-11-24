"""The edge device (the patient's phone): it applies a simple on-device rule and keeps messages while the network is down.

Edge rule: the points rule from svitals.labels on the cleaned values. If it says Critical, the message is marked
`edge_critical`, so the phone can warn the patient at once, with no network.

When the connection returns, stored messages are sent OLDEST FIRST. I also built and tested sending Critical ones first
(`critical_first=True`): it gained a few seconds but one patient in twelve got no alert, because a reading that jumps the
queue makes the whole backlog arrive out of order (notebook 03, ADR 3). Messages keep the same message_id when resent,
so the API can ignore duplicates.
"""
from collections import deque

from svitals.cleaning import clean_vitals, is_usable
from svitals.labels import score_reading
from svitals.vitals import VITALS


class EdgeDevice:
    def __init__(self, send, diabetic=False, buffer_limit=2000, critical_first=False):
        """send(message) must return True if the message was delivered, False if the network or server is down."""
        self.send = send
        self.diabetic = bool(diabetic)
        self.buffer = deque()
        self.buffer_limit = buffer_limit
        self.critical_first = critical_first
        self.dropped = 0

    def edge_status(self, message):
        clean, _, valid_core = clean_vitals({v: message.get(v) for v in VITALS}, self.diabetic)
        if not is_usable(valid_core):
            return "NoData"
        return score_reading(clean, self.diabetic)["status"]

    def submit(self, message):
        """Take a new reading: mark it, store it, and try to send everything waiting."""
        message = dict(message)
        message["edge_critical"] = self.edge_status(message) == "Critical"
        if len(self.buffer) >= self.buffer_limit:        # the phone has limited memory: drop the oldest non-critical
            for i, m in enumerate(self.buffer):
                if not m.get("edge_critical"):
                    del self.buffer[i]
                    self.dropped += 1
                    break
        self.buffer.append(message)
        return self.flush()

    def flush(self):
        """Send waiting messages, oldest first (or Critical ones first if `critical_first`). Stops at the first failure.
        Returns the number delivered."""
        delivered = 0
        while self.buffer:
            i = 0
            if self.critical_first:
                i = min(range(len(self.buffer)), key=lambda k: (not self.buffer[k].get("edge_critical"), k))
            if not self.send(self.buffer[i]):
                break
            del self.buffer[i]
            delivered += 1
        return delivered
