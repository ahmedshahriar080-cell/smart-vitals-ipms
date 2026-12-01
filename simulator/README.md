# simulator/: the IoT-style sensor feed (R2, R9)

Real hardware is not needed: the brief allows readings to be simulated in software. No real patient data is used.

| File | What it does |
|---|---|
| `generator.py` | Simulated patients and their readings: a personal baseline, slow drift, a daily rhythm and deterioration episodes, plus problems added on purpose (dropouts, glitches, frozen sensors) |
| `edge.py` | The patient's phone: a quick on-device check, a buffer while the network is down, and sending oldest first when it returns (ADR 3) |
| `run.py` | Sends readings to the API: `python -m simulator.run --patients 15 --live` (all 15 demo patients; the first minute replays 2 hours of history, then one reading per patient every 5 seconds: 720 readings, 1 hour, or as many as `--live-readings` asks; Docker asks for 8,640, 12 hours). Some messages arrive late or twice on purpose, to test R9 |
| `build_dataset.py` | Rebuilds the training data: `python -m simulator.build_dataset` |

How the data is made, and its limits: [`../data/DATA_CARD.md`](../data/DATA_CARD.md).
