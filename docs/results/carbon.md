# Carbon estimate (SCI per patient-day)

Software Carbon Intensity: **SCI = ((E x I) + M) per R** (Green Software Foundation; ISO/IEC 21031:2024). Made by `python -m tools.carbon`.

**Result: about 1.61 g CO2e per patient-day**, or 0.40 g if Smart Vitals uses a quarter of a server that is already running.

## What I counted

| | Value | Where it comes from |
|---|---|---|
| Scenario | 500 patients, one reading a minute: 720,000 readings a day | MedLink pilot, as in the Week 11 example |
| E: energy | 0.972 kWh a day: server 960 Wh + model 12.08 Wh | Model time **measured on this computer**; 40 W server and 15 W extra while classifying are **illustrative** |
| I: carbon intensity | 126 g CO2e per kWh | GB electricity, 2025 average (Carbon Brief, 2026) |
| M: embodied carbon | 685 g a day | **Illustrative:** 1 tonne to make the server, kept 4 years |
| R: functional unit | one patient-day | |

**Boundary:** the server running the API, dashboard and database, and the model. **Left out:** the patients' phones and sensors, the network, the clinicians' computers, and training the model (a minute, once).

![Where the carbon comes from](carbon.png)

## What it shows

- **The model is about 1.2% of the energy.** The always-on server, and above all **making** it, are the big parts. Shrinking the model would save almost nothing.
- So the greener choices are about hardware: run the three containers on a **server that is already running** (SCI falls from 1.61 to 0.40 g), keep hardware longer, and switch off what sits idle.
- A smaller model would not be worth it if it missed more Critical readings: patient safety comes first.

## How fast each model is

| Model | ms per reading, one at a time | ms per reading, batch of 1,000 | Model energy, Wh a day (500 patients) |
|---|---|---|---|
| gradient boosting (mine) | 4.03 | 0.0157 | 12.08 |
| random forest | 7.04 | 0.0173 | 21.12 |
| logistic regression | 1.39 | 0.002 | 4.16 |

## Greener choices in my design, and what is left

| Choice | Effect |
|---|---|
| Gradient boosting model, 463 KB | Small and fast. The random forest file was 5,486 KB in notebook 02, about 12 times bigger, for a similar recall (`docs/results/model_comparison.md`) |
| One Docker image for all three services, on one small server | No extra machines |
| Old readings and alerts can be purged (`/admin/purge`) | Less storage, and less personal data kept (UK GDPR storage limitation) |
| **Still to improve:** the Alerts page reloads every 15 s | 5,760 page loads a day for each open screen, even when nothing changes. Pushing updates only when something changes would cut most of them |
| The Ward Overview fetches only its new HTML every 5 s (measured: about 19 KB for 5 streaming patients and 3 open alerts) instead of reloading the whole page (89 KB), and stops asking while its tab is in the background; its one-vital chart (about 50 KB) is redrawn once a minute | About a fifth of the traffic of reloading the page as often. Pushing updates only when something changes (server-sent events), or compressing the response, would cut it further |
| The patient page fetches only its live parts every 5 s (vital cards, health status, recent readings: about 12 KB) | Instead of reloading the 63 KB page. **Still to improve:** it redraws its trend chart once a minute, a 150 KB picture made on the server; sending only the new points and drawing them in the browser would cut most of that |
| **Still to improve:** the phone sends every reading | Sending only changes, or a summary, when the patient is stable would save radio energy on the phone |
