"""The IoT-style feed: sends simulated readings to the API. Run:  python -m simulator.run --api http://localhost:5000 --patients 15

  replay (default): sends the last `--minutes` minutes of history for each patient, ending now, as fast as it can.
  --live          : then keeps sending one new reading per patient every `--interval` seconds, stamped with the current time.
Each patient has an EdgeDevice (the phone): if the API cannot be reached the readings wait in its buffer and are sent
when it comes back, oldest first. The device key is read from the DEVICE_KEY environment variable."""
import argparse
import os
import time
from datetime import datetime, timedelta, timezone

import requests

from simulator.edge import EdgeDevice
from simulator.generator import simulate_cohort, to_messages


def make_sender(api, key, counts):
    def send(message):
        body = {k: v for k, v in message.items() if not k.startswith("_")}
        try:
            r = requests.post(api + "/ingest", json=body, headers={"X-Device-Key": key}, timeout=5)
        except requests.RequestException:
            return False                                   # network or server down: keep it in the buffer
        if r.status_code >= 500:
            return False
        if r.status_code >= 400:
            counts["rejected"] += 1
            print("rejected:", message["message_id"], r.status_code, r.text[:80])
        elif r.json().get("result") == "duplicate":
            counts["duplicate"] += 1                       # the API has this message already and ignored it
        else:
            counts["stored"] += 1
        return True                                        # delivered (a rejected message is not worth resending)
    return send


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", default=os.environ.get("API_URL", "http://127.0.0.1:5000"))
    ap.add_argument("--patients", type=int, default=15)          # every demo patient made by app.seed
    ap.add_argument("--minutes", type=int, default=120, help="minutes of history to replay")
    ap.add_argument("--live", action="store_true", help="keep sending one reading per patient every --interval seconds")
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--live-readings", type=int, default=720,
                    help="how many live readings per patient before stopping (720 at 5 s = 1 hour; 8640 = 12 hours)")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)
    key = os.environ.get("DEVICE_KEY", "")
    if not key:
        raise SystemExit("DEVICE_KEY is not set (see .env.example)")
    total = args.minutes + (args.live_readings if args.live else 0)
    cohort = simulate_cohort(args.patients, total, seed=args.seed)
    patients = cohort.attrs["patients"]
    start = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=args.minutes)
    # Every run gets its own message ids. Without this, a second run re-uses the ids of the first one and the API
    # (correctly) ignores every reading as a duplicate, so the dashboard keeps showing the old run.
    run_id = datetime.now(timezone.utc).strftime("%y%m%d%H%M%S")
    counts = {"stored": 0, "duplicate": 0, "rejected": 0}
    devices = {p.patient_id: EdgeDevice(make_sender(args.api, key, counts), diabetic=bool(p.diabetic)) for p in patients.itertuples()}

    def submit(m):
        body = {k: v for k, v in m.items() if not k.startswith("_")}
        body["message_id"] = f"{run_id}-{body['message_id']}"
        devices[m["patient_id"]].submit(body)

    history = cohort[cohort["minute"] < args.minutes]
    sent = 0
    for m in to_messages(history, start, seed=args.seed):
        submit(m)
        sent += 1
    waiting = sum(len(d.buffer) for d in devices.values())
    print(f"replayed {sent} messages for {args.patients} patients: {counts['stored']} stored, "
          f"{counts['duplicate']} duplicates ignored, {counts['rejected']} rejected, {waiting} waiting (API not reachable)")
    if args.live:
        print(f"live: one new reading per patient every {args.interval:g} s for {total - args.minutes} readings. Stop with Ctrl+C.")
        for minute in range(args.minutes, total):
            now = datetime.now(timezone.utc)
            rows = cohort[cohort["minute"] == minute]
            for m in to_messages(rows, now - timedelta(minutes=minute), seed=minute, problems={"delay": 0}):
                submit(m)
            time.sleep(args.interval)
        print("live feed finished. Run the command again to send more.")


if __name__ == "__main__":
    main()
