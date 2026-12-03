"""Carbon estimate (Output 3, sustainability): how much CO2e Smart Vitals causes per patient-day, using the Software
Carbon Intensity method, SCI = ((E x I) + M) per R (Green Software Foundation; ISO/IEC 21031:2024), as in Week 11.

The model's speed is MEASURED on this computer. The watts and the embodied carbon of the server are ILLUSTRATIVE
values (the same as the Week 11 example), so the result is an estimate of scale, not a measurement.

Run:  python -m tools.carbon        (about 30 seconds)      Writes docs/results/carbon.md and docs/results/carbon.png."""
import time
import sys
from pathlib import Path

from svitals.features import FEATURES
from svitals.model_io import load_model
from svitals.training import SEED, load_training_frame, make_models, patient_split

ROOT = Path(__file__).resolve().parents[1]

PATIENTS = 500                 # scenario: a MedLink pilot (the Week 11 example)
READINGS_PER_DAY = 24 * 60     # one reading a minute per patient
CPU_W = 15                     # illustrative: extra watts while one core is busy classifying
SERVER_W = 40                  # illustrative: a small server, on all day
GRID_G_PER_KWH = 126           # GB electricity, 2025 average (Carbon Brief, 2026, from NESO data)
EMBODIED_G = 1_000_000         # illustrative: 1 tonne CO2e to make the server
SERVER_LIFE_DAYS = 4 * 365     # kept for 4 years
DASHBOARD_REFRESH_S = 15       # the Alerts page reloads itself every 15 seconds
BLUE, INK, MUTED = "#257de0", "#191919", "#666666"


def time_per_reading(model, X, live_n=300, batch_n=1000):
    """Milliseconds per reading: one at a time (as the API does it) and in a batch of 1,000."""
    rows = [X.iloc[[i]] for i in range(live_n)]
    model.predict_proba(rows[0])                                         # warm up
    t0 = time.perf_counter()
    for r in rows:
        model.predict_proba(r)
    live = (time.perf_counter() - t0) / live_n * 1000
    batch = X.iloc[:batch_n]
    t0 = time.perf_counter()
    model.predict_proba(batch)
    return live, (time.perf_counter() - t0) / batch_n * 1000


def model_wh_per_day(ms_per_reading):
    busy_hours = PATIENTS * READINGS_PER_DAY * ms_per_reading / 1000 / 3600
    return CPU_W * busy_hours


def sci(e_kwh, m_g, r):
    """Grams of CO2e per functional unit (here one patient-day)."""
    return (e_kwh * GRID_G_PER_KWH + m_g) / r


def chart(parts, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names, values = list(parts), list(parts.values())
    fig, ax = plt.subplots(figsize=(8, 2.6), dpi=150)
    bars = ax.barh(names[::-1], values[::-1], color=BLUE, height=0.55)
    for b, v in zip(bars, values[::-1]):
        ax.text(b.get_width() + max(values) * 0.01, b.get_y() + b.get_height() / 2, f"{v:,.1f} g", va="center", fontsize=8.5, color=INK)
    ax.set_xlim(0, max(values) * 1.15)
    ax.set_xlabel("grams of CO2e per day, 500 patients (server watts and embodied carbon are illustrative)", fontsize=8.5, color=MUTED)
    ax.tick_params(axis="y", labelsize=9, colors=INK); ax.tick_params(axis="x", labelsize=8, colors=MUTED)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("Where Smart Vitals' carbon comes from: the model is the smallest part", fontsize=10, loc="left", color=INK)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def main():
    sys.stdout.reconfigure(errors="replace")       # never crash on a character the terminal cannot show
    df = load_training_frame(ROOT / "data" / "sim_vitals.csv")
    learn, test = patient_split(df)
    X_test = df.iloc[test][FEATURES]
    final, info = load_model(ROOT / "models" / "model.joblib")
    models = {f"{info['name']} (mine)": final}
    for name in ("random forest", "logistic regression"):
        models[name] = make_models(SEED)[name].fit(df.iloc[learn][FEATURES], df.iloc[learn]["status"])

    rows = {}
    for name, m in models.items():
        live, batch = time_per_reading(m, X_test)
        rows[name] = {"ms per reading, one at a time": round(live, 2), "ms per reading, batch of 1,000": round(batch, 4),
                      "model energy, Wh a day": round(model_wh_per_day(live), 2)}
    mine = rows[f"{info['name']} (mine)"]
    model_wh = mine["model energy, Wh a day"]
    server_wh = SERVER_W * 24
    e_kwh = (server_wh + model_wh) / 1000
    m_day = EMBODIED_G / SERVER_LIFE_DAYS
    parts = {"making the server (4-year share)": m_day, "server running all day": server_wh / 1000 * GRID_G_PER_KWH,
             "model classifying readings": model_wh / 1000 * GRID_G_PER_KWH}
    sci_now = sci(e_kwh, m_day, PATIENTS)
    sci_shared = sci(e_kwh / 4, m_day / 4, PATIENTS)
    share = model_wh / (server_wh + model_wh)
    polls = 24 * 3600 // DASHBOARD_REFRESH_S
    chart(parts, ROOT / "docs" / "results" / "carbon.png")
    kb = round((ROOT / "models" / "model.joblib").stat().st_size / 1024)

    table = "\n".join(["| Model | ms per reading, one at a time | ms per reading, batch of 1,000 | Model energy, Wh a day (500 patients) |",
                       "|---|---|---|---|"] + [f"| {n} | {r['ms per reading, one at a time']} | {r['ms per reading, batch of 1,000']} | {r['model energy, Wh a day']} |"
                                              for n, r in rows.items()])
    md = f"""# Carbon estimate (SCI per patient-day)

Software Carbon Intensity: **SCI = ((E x I) + M) per R** (Green Software Foundation; ISO/IEC 21031:2024). Made by `python -m tools.carbon`.

**Result: about {sci_now:.2f} g CO2e per patient-day**, or {sci_shared:.2f} g if Smart Vitals uses a quarter of a server that is already running.

## What I counted

| | Value | Where it comes from |
|---|---|---|
| Scenario | {PATIENTS} patients, one reading a minute: {PATIENTS * READINGS_PER_DAY:,} readings a day | MedLink pilot, as in the Week 11 example |
| E: energy | {e_kwh:.3f} kWh a day: server {server_wh} Wh + model {model_wh} Wh | Model time **measured on this computer**; {SERVER_W} W server and {CPU_W} W extra while classifying are **illustrative** |
| I: carbon intensity | {GRID_G_PER_KWH} g CO2e per kWh | GB electricity, 2025 average (Carbon Brief, 2026) |
| M: embodied carbon | {m_day:.0f} g a day | **Illustrative:** 1 tonne to make the server, kept 4 years |
| R: functional unit | one patient-day | |

**Boundary:** the server running the API, dashboard and database, and the model. **Left out:** the patients' phones and sensors, the network, the clinicians' computers, and training the model (a minute, once).

![Where the carbon comes from](carbon.png)

## What it shows

- **The model is about {share:.1%} of the energy.** The always-on server, and above all **making** it, are the big parts. Shrinking the model would save almost nothing.
- So the greener choices are about hardware: run the three containers on a **server that is already running** (SCI falls from {sci_now:.2f} to {sci_shared:.2f} g), keep hardware longer, and switch off what sits idle.
- A smaller model would not be worth it if it missed more Critical readings: patient safety comes first.

## How fast each model is

{table}

## Greener choices in my design, and what is left

| Choice | Effect |
|---|---|
| Gradient boosting model, {kb} KB | Small and fast. The random forest file was 5,486 KB in notebook 02, about {round(5486 / kb)} times bigger, for a similar recall (`docs/results/model_comparison.md`) |
| One Docker image for all three services, on one small server | No extra machines |
| Old readings and alerts can be purged (`/admin/purge`) | Less storage, and less personal data kept (UK GDPR storage limitation) |
| **Still to improve:** the Alerts page reloads every {DASHBOARD_REFRESH_S} s | {polls:,} page loads a day for each open screen, even when nothing changes. Pushing updates only when something changes would cut most of them |
| The Ward Overview fetches only its new HTML every 5 s (measured: about 19 KB for 5 streaming patients and 3 open alerts) instead of reloading the whole page (89 KB), and stops asking while its tab is in the background; its one-vital chart (about 50 KB) is redrawn once a minute | About a fifth of the traffic of reloading the page as often. Pushing updates only when something changes (server-sent events), or compressing the response, would cut it further |
| The patient page fetches only its live parts every 5 s (vital cards, health status, recent readings: about 12 KB) | Instead of reloading the 63 KB page. **Still to improve:** it redraws its trend chart once a minute, a 150 KB picture made on the server; sending only the new points and drawing them in the browser would cut most of that |
| **Still to improve:** the phone sends every reading | Sending only changes, or a summary, when the patient is stable would save radio energy on the phone |
"""
    (ROOT / "docs" / "results" / "carbon.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
