# dashboard/: the clinician dashboard (R4, R5, R8, R10)

A Flask web app that talks to the API with the clinician's login token; it never touches the database directly. Start it with `python -m dashboard.app` (port 8000), or with Docker.

**Design idea:** a digital version of the paper NEWS2 observation chart. Each vital sign is coloured by its points in the same rule that labelled the training data (`svitals.labels.score_reading`): plain 0, yellow 1, amber 2, red 3, grey stripes for no reading. The trend charts use the same colours as background bands.

**Colours:** the "Midnight" theme, dark like a hospital bedside monitor. Every colour of the pages is in `templates/_theme.html`; the trend chart's colours are `CHART` and `BAND` in `app.py`. The point and status colours carry meaning, so a new theme must keep them yellow, amber and red.

| Page | What it shows |
|---|---|
| Sign in | Username and password, with a small example of how to read the board |
| Ward board (`/`) | A triage board that fits one screen: a side panel on the left (the ward pulse, the open alerts, how to read a card) and one card per patient in three lanes, Act now (Critical, or an unacknowledged alert), Watch (Warning, or a rejected reading) and Stable. Each card has coloured vital tiles, the total score in a ring coloured by the NEWS2 bands, the model's status and confidence, the last 60 heart-rate readings, time of the last reading and open alerts. The ward pulse counts every patient once. A lane with many patients scrolls inside itself, so the page itself never scrolls (on a narrow screen it falls back to one long page). Every 5 seconds it fetches new rows from `/monitor/data` (drawn by the same template, `_board.html`) instead of reloading; it pauses while its tab is in the background. Offline patients are tucked away only if nothing is wrong. In the side panel, **alert tickets** list every open alert (oldest first) with the reasons, a countdown to escalation that ticks every second, Open chart and Acknowledge. The browser tab shows the number of open alerts, so it is seen from another tab. A **new** alert that arrives while the board is open pops up in the corner for 15 seconds (with Open chart), the tab title blinks and the bell's count goes up. Stable patients are small one-line cards, so the board stays short |
| Patient | The latest reading as a coloured strip and the status, updated every 5 seconds from `/patient/<id>/data` (clinicians and admins; it asks the API's `/monitor` for this one patient, so the audit log is not filled by every refresh), the model's confidence, trend charts (1, 6 or 12 hours) on coloured bands: each line is the middle value (median) of every few minutes with a soft band from lowest to highest, so sensor noise and fast live readings do not hide the trend; each panel shows a sensible minimum range so small noise does not look dramatic; the chart is redrawn every minute, alerts, sensor problems handled, and alert limits for this patient only |
| Alerts | Alerts counted as open, escalated or acknowledged, with filters and an Acknowledge button |
| Notifications | The bell in the top bar: my own alerts and escalations, and how many are not acknowledged yet |
| Audit log | Admin only: who looked at or changed what |

`app.py` holds the routes, builds the board rows (`build_board`) and draws the trend charts with matplotlib; `templates/` holds the pages. Every form carries a token against cross-site request forgery.
