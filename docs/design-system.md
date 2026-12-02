# Design system: the Smart Vitals dashboard

How the dashboard looks and behaves, and why. Every colour, component and rule here exists in the code:
the colours in [`dashboard/templates/_theme.html`](../dashboard/templates/_theme.html), the ward board in
[`home.html`](../dashboard/templates/home.html) and [`_board.html`](../dashboard/templates/_board.html),
the shared frame in [`base.html`](../dashboard/templates/base.html), the patient page in [`patient.html`](../dashboard/templates/patient.html)
and the sign-in page in [`login.html`](../dashboard/templates/login.html). Screenshots: [`docs/screenshots`](screenshots/README.md).

**Built with:** Flask and Jinja templates, plain CSS and about 90 lines of plain JavaScript. No front-end framework and
no build step, on purpose (see *Decisions* at the end).

## 1. Design goals

| Goal | What it means here | How the design meets it |
|---|---|---|
| **Easy to read** | A clinician sees in 2 seconds who needs help | One card per patient, most urgent first, like the bedside-monitor dashboards it was modelled on. The frame says what to do in shape as well as colour (solid red act now, dashed amber watch, plain stable); the score sits big in the corner; each vital has its icon, name and unit, and is tinted only when it scores NEWS2-style points |
| **Simple** | One page, one job, less shown first | The ward board shows only the alert bar, four summary cards, the patients and, on the right, the ward summary and quick actions. Everything else is one click away: *How it works* and *Settings* open as pop-ups, and Alerts and Records are pages in the sidebar (progressive disclosure) |
| **Structured** | Every part is explained the same way | Every panel starts with a title and one line saying what it shows; *How to read a card* (top right of the patients) opens the key |
| **Discoverable** | Nothing important is hidden | The alert bar across the top always shows the oldest open alert with Open chart and Acknowledge (green when there is none), and nothing covers it; a new alert also pops up at the bottom right, makes the bar pulse and the tab title blink |
| **Accessible** | Keyboard, screen reader, colour-vision differences | WCAG 2.1 AA contrast (measured below), focus ring, skip link, labels on every region, a number and a word beside every colour |
| **Standard and unique** | Familiar health-dashboard layout, its own look | The layout of a modern health dashboard (sidebar, welcome header, alert bar, tinted summary cards, patient cards with a monitor strip and the score in the corner, a summary in words, quick actions), in one blue, with amber and red kept for patients who need a clinician. The summary looks like the AI summaries in the reference, but it is written by fixed rules, so it is never made up |

## 2. Colour system: "Charcoal", three colours, one meaning each

A dashboard is easier to read, and looks calmer and more professional, when it uses few colours and each one always means
the same thing. Smart Vitals uses **three**, on a **neutral charcoal** page (Joy's pick of the two finalists): near-black like a
hospital monitor, so nothing is tinted and the alarm colours stand out cleanly.

| Colour | Means | Where |
|---|---|---|
| **Blue**, one hue (222°) in darker and lighter shades | Everything that is not an alarm | Buttons `#244BA8`, links and icons `#9DB6EF`, *Normal* `#6989D3`, the heart-rate line of a stable patient. The page `#121316`, cards `#1C1D21` and sidebar `#0C0D0F` are neutral charcoal, not a colour |
| **Amber** `#F59E0B` | Watch | *Warning*; a vital that scores 1 point (light amber) or 2 points (amber); the dashed frame of a *Watch* card; an escalated alert |
| **Red** `#F87171` | Act now | *Critical*; open alerts; a vital that scores 3 points; the solid frame of an *Act now* card |

So on a quiet ward the screen is charcoal and blue, and anything amber or red is something to look at. Red is never used for buttons or the menu (it was in the earlier crimson theme), so it only ever means *act now*.

**Glass.** Panels, cards, pop-ups and the sign-in card are frosted glass: slightly see-through, with a soft blur of the canvas
behind them (`backdrop-filter`), a gentle top-left-to-bottom-right gradient and a thin light edge, on a canvas with the faintest
cool glow. The glass stays neutral charcoal, so it adds depth without adding a colour. It is all in
[`_glass.html`](../dashboard/templates/_glass.html) (loaded after every page's own styles) with its values in `_theme.html`;
a theme without glass values keeps plain surfaces, and browsers without blur get solid ones. Every text colour was measured on
the lightest point of the glass over the brightest part of the canvas: 5.6:1 or more. Red and amber never stand
alone: they always come with a word (*Critical*, *Watch*), a number (the points, the score) or a frame shape (solid, dashed).

**What was taken out to get here.** Every vital used to have its own colour (rose, sky, green, orange, violet), each summary
card and quick action another, and points used yellow, orange and red. All of them are now blue; points use amber for 1 and 2
and red for 3. A patient's risk group (low, medium, high) is a fixed fact, not an alarm, so it is said in words in blue.

| Role | Tokens | Used for |
|---|---|---|
| Canvas, cards, sidebar | `--bg`, `--surface`, `--surface-2`, `--side-bg`, `--side-card` | Shades of the one blue, darkest for the frame |
| Text | `--ink`, `--muted` | Main text; labels, times and supporting text (blue-grey) |
| Brand | `--accent`, `--strong`, `--on-strong`, `--logo` | Light blue links, icons and logo; blue buttons with white text |
| Vitals and summary cards | `--v-hr` … `--v-glu`, `--k-patients` | All the same blue; `--k-crit` and `--k-alert` red and `--k-warn` amber, only when the count is above 0 |
| Status (fixed meaning) | `--ok`/`--ok-dot`, `--warn`/`--warn-dot`, `--crit`/`--crit-dot` | Normal blue, Warning amber, Critical red |
| NEWS2-style points (fixed meaning) | `--p1e`/`--p1-ink` … `--p3e`/`--p3-ink` | 1 point light amber, 2 points amber, 3 points red |
| Trend chart | the `chart-colours` line at the end of `_theme.html` | Read by `app.py`, so the chart always matches the pages |

**One file per theme.** Every colour, the chart's included, is in [`dashboard/templates/_theme.html`](../dashboard/templates/_theme.html).
To change the look, copy a file from [`docs/themes/`](themes/) over it and restart the dashboard: *Monochrome teal* (built on
`#0E4749`) and *Monochrome warm stone* (light, built on `#E9E7E1`) follow the same three-colour rule; *Warm stone*, *Crimson night*
and *Deep teal* are the earlier, more colourful versions.

### Measured contrast (WCAG 2.1, minimum 4.5:1 for text)

| Pair | Contrast |
|---|---|
| Body text on a glass panel | 13.4 |
| Any text on glass (lightest glass point over the brightest canvas glow, red and amber tints included) | 5.6 at least |
| Muted text on a glass panel / on an *Act now* card / on the page | 7.6 / 6.1 / 9.2 |
| Muted text on the strongest corner of a tinted card | 4.9 at least |
| Links on a glass panel; white on the blue button (its lightest end) | 7.6; 5.7 |
| White on the red count badge | 4.8 |
| Normal / Warning / Critical text on its soft pill | 7.0 / 8.5 / 8.8 |
| 1-point / 2-point / 3-point number on its tint | 10.2 / 8.0 / 6.7 |
| Sidebar: text / muted text on the feed box | 15.3 / 7.8 |

The other themes were measured the same way: at least 4.6:1 (teal), 4.8:1 (warm stone) and 5.6:1 (blue) for every text.

### How it got here

| Theme | Why it changed |
|---|---|
| Midnight, Graphite, Indigo (dark) | Measured, all passed AA; replaced after a review against real health dashboards |
| Night blue (navy, blue-to-purple glow) | Busy: glowing cards, weights up to 800, and two layout bugs (below) |
| Slate, then Clinical (light) | Tried in review; calmer, but too plain for the brief |
| Deep teal (#0E4749) | The reference layout in teal; kept as an alternative block of values |
| Crimson night | The reference layout in the second reference's colours: charcoal and crimson; kept in `docs/themes/crimson-night.html` |
| Warm stone | Joy's #E9E7E1: a light stone page with white cards, the dark sidebar and crimson; kept in `docs/themes/warm-stone.html` |
| Four dark colours tried (#1F2E2C, #131F39, #180E3F, #324947) | Each still used many colours at once |
| Light glass (from a pasted prompt) | Not chosen: Joy kept the three-colour blue and asked for the glass effect on it |
| Monochrome blue, glass | One hue in shades, built on #131F39, on frosted glass; kept in `docs/themes/monochrome-blue.html` |
| **Charcoal, glass** | Joy compared the blue board with the charcoal-and-crimson one and preferred the charcoal page. Kept: the charcoal page from that one, and blue buttons, the three-colour rule and glass from the blue one, so red still means only *act now* |

| Bug found in review | Fix |
|---|---|
| The new-alert pop-up sat at the bottom right, **covering the open alerts and their Acknowledge buttons** | Acknowledge now lives in the alert bar at the top, which nothing covers; the pop-up sits at the bottom right, where it covers nothing you need to click |
| On Stable cards **the temperature and the score ring could collide** when glucose was shown | Every patient card uses the same fixed layout |

## 3. Layout and components

```
┌ sidebar ─────┐┌──────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ♥ Smart      ││ (DK) Welcome back, Dr Khan                            (?) How it works · 2 Dec · bell 3                  │
│   Vitals     ││ ┌ (!) P001 needs a clinician · HR 168 (3 points)  escalates in 1:28  +2 more  Open chart [Acknowledge] ┐ │
│ Ward board   ││ └──────────────────────────────────────────────────────────────────────────────────────────────────────┘ │
│ Alerts 3     ││ ┌ Patients 5 ┐  ┌ Critical 0 ┐  ┌ Warning 1 ┐  ┌ Open alerts 3 ┐   (tinted, with waves)                  │
│ Records      ││ ┌ Patients 5 ─────────────────────────────────────────────────────────┐ ┌ ✦ Ward summary ──────┐         │
│ Settings     ││ │ ┏ P001 Warning  [1] ━┓ ┏ P003 …        [3] ━┓ ┌ P004 …        [2] ╌┐│ │ (2/5) 3 need action  │         │
│ Log out      ││ │ ┃ ~~heart rate~~~~•  ┃ ┃ ~~~~~~~~~~~~~~~~•  ┃ ╎ ~~~~~~~~~~~~~~~~•  ╎│ │ • P001: alert waiting│         │
│              ││ │ ┃ HR SpO2  BP   Temp ┃ ┃ …                  ┃ ╎ …                  ╎│ ├ Quick actions ───────┤         │
│              ││ │ ┃ 99  98 120/80 37.3 ┃ ┃                    ┃ ╎                    ╎│ │ Open P001 · History  │         │
│              ││ │ ┗ Act now · 1 alert ━┛ ┗ Act now ━━━━━━━━━━━┛ └ Watch ╌╌╌╌╌╌╌╌╌╌╌╌╌┘│ │ Export CSV · Limits  │         │
│ ● Device feed││ │  (P005, P006: plain frames, stable)                                 │ └──────────────────────┘         │
│   connected  ││ └─────────────────────────────────────────────────────────────────────┘ └──────────────────────┘         │
└──────────────┘└─────────────────────────────────────────────────────────────────────────────────── pop-up ▸ bottom right ┘
```

| Part | What it shows |
|---|---|
| **Sidebar** | The heart logo, *Smart Vitals · Health Monitoring System*, the pages (Ward board, Alerts with its count, Audit log for admins, Log out), and at the bottom the **Device feed connected** box with a heartbeat line; it says *Live · updated 20:55:35* and turns red with *Connection lost · retrying* if the updates stop. On a laptop (861 to 1499 px wide) the sidebar shrinks to icons |
| **Header** | The user's initials, *Welcome back,* the name, and their role and organisation (*Clinician · MedLink Community Health Trust*); on the right the date and time and the notifications bell |
| **Summary cards** | Patients (and sensors streaming), Critical, Warning, Open alerts. Each tinted in its own colour, with an icon and a soft wave along the bottom; a card at 0 is paler |
| **Alert bar** | *Across the top, always in view.* The oldest open alert: *P001 needs a clinician*, its reasons, the escalation countdown, *+2 more* (to the Alerts page), Open chart and Acknowledge. Amber once escalated; green *No alerts at the moment* when there is none, so the page never jumps |
| **Patients** | *Most urgent first. Click a card for details.* One card per patient, three to a row; a short last row widens to fill the panel (5 patients = 3 + 2 wide), and with 4 or more patients the cards grow to the panel's height, the extra room going to a bigger heart-rate strip, so the panel is never half empty. Vital numbers are medium weight (500), like professional monitors; sans-serif with tabular figures, never a serif. At the top: the ID and the model's decision as a pill; risk, age and conditions; and the **score** big in the corner, tinted by its NEWS2 band. Then a **monitor strip**: the heart rate over the last hour on a faint grid, with a beating dot at the end. Then the **five vitals**, each with its own icon and name, the number and its unit; a vital that scores 1 or 2 points is tinted amber, 3 points red. At the bottom: what to do (*Act now*, *Watch*, *Stable*), the time of the last reading, and *1 alert waiting* or *Open ›*. The **frame** says what to do in shape as well as colour: **solid red** act now (Critical, or an alert nobody has acknowledged), **dashed amber** watch (Warning, or a rejected reading), **plain** stable. A card flashes when its patient gets a new alert |
| **Ward summary** | *Written from the live readings by fixed rules.* A ring that fills with the share of stable patients (*3/5 stable*), coloured green, amber or red; a headline (*2 patients need action*, *1 patient to watch*, *All patients stable*); up to three short lines for the patients at the top of the list, each with the vital that scores the most points (*P003: Critical · heart rate 113 bpm*, *P005: alert waiting*), *and 2 more in the list* if there are more, and any sensor that is offline. No AI: the same rules as the list, put into words |
| **Quick actions** | Four tiles: Open (the patient at the top of the list), Alert history, **Export CSV** (the list as a CSV file: the same patients as the board, written to the audit log, no caching, and a cell that starts with = + - or @ is made safe so a spreadsheet cannot run it) and **Alert limits** (the Settings page). Clinicians and admins only |
| **How it works** (pop-up) | From the header, or *How to read a card* above the patients. Four numbered ideas: every reading gets points (with the 1, 2, 3 point tints), the model makes the decision (the three pills), cards are sorted by what to do (the three frames), and alerts reach a person and are followed up (escalation after 5 minutes, all audited) |
| **Settings** (pop-up) | From the sidebar. Refresh interval (5 s, 10 s, 30 s or Paused), alert pop-ups on or off, a link to each patient's alert limits, and *Reset defaults*. Saved in this browser only: they change how the screen behaves, never the data. Pop-ups off never hides an alert (the bar, the bell and the tab title still show it); while paused, the side panel and the patients' heading say *Updates paused* |
| **Records page** | Two tabs, one job each. **Vitals history**: readings newest first, filtered by patient, status (Normal, Warning, Critical) and period (15 minutes to 12 hours), at most the newest 100; each vital tinted by its points, with the score and the model's decision. **Alert log**: every alert's outcome (acknowledged, escalated or open), who acknowledged it and how long it took, with the totals and the median time to acknowledge. *Export CSV* (latest readings) at the top. Acting on open alerts stays on the Alerts page |
| **Alert limits page** (`/settings`) | Each patient's own alert limits in one table (*Model only* when none are set), each with *Change* (to that patient's limits form). Reached from the Settings pop-up and the *Alert limits* quick action |
| **Patient page** | Four vital cards like the reference (icon, value, change from an hour ago, what the points mean, a trend wave), the trend chart beside *Health status*, then recent readings beside the patient's alerts, sensor problems and alert limits; all updated live |
| **Sign-in page** | A split screen: on the left the brand panel (logo, *Remote patient monitoring*, three short points, "simulated patients only, not a medical device"); on the right the sign-in card (username, password with show or hide and a Caps Lock warning, *Remember me*, Sign in, and a *Demo access* note naming the accounts, never the password) |

**Typography:** Inter if the computer has it, then Segoe UI Variable (Windows), then the system font: no web-font download.
Every number uses tabular figures, so digits do not jitter during the 5-second updates. Two weights: regular (400) for labels
and supporting text, semi-bold (600) for names, numbers and headings.

## 4. Interaction patterns

| Pattern | Behaviour |
|---|---|
| Live update | The board fetches only its cards every 5 seconds (or 10 or 30, or paused, from Settings); the patient page its latest reading on the same interval and its chart every minute. Both pause while the tab is hidden |
| New alert | **One pop-up at a time**, at the bottom right where it covers nothing you need, for 15 seconds (or until closed): a newer alert replaces it, and several at once read "P005 needs a clinician (+1 more)". The alert bar and the patient's card pulse; the tab title blinks "New alert: P005"; the bell's count goes up. Settings can turn the pop-up off, never the rest |
| Escalation countdown | Ticks every second on each open alert; amber when escalated to the admins |
| Acknowledge | One click from the alert bar, the Alerts page or the patient page; the dashboard comes back to where you were |
| Remember me | Off by default (shared ward computers). Ticked, the sign-in survives closing the browser, but never longer than the API's 60-minute sign-in |
| Tooltips | Hover a value for its name, unit and points; the ring for what the score means; a patient's details line for the full list of conditions |
| Motion | The pop-up slides in, the alert bar's bell rings now and then, and the last point of each heart-rate line beats. All motion stops for people who ask for reduced motion |

## 5. Component library

| Component | Class or macro | Notes |
|---|---|---|
| Summary card | `.kpi.k-patients`, `.k-crit`, `.k-warn`, `.k-alert`, `.zero`; macro `wave()` | Tint, icon, number, line, wave |
| Panel top | `.sec-head` (title `h2`, one line `p`, optional link) | The same on every panel |
| Pop-up window | `dialog.dlg`, `.dlg-head`, `.seg`, `.switch`, `.how`; `SV` (settings) in `base.html` | Settings and How it works; Esc or a click outside closes it |
| Glass | `_glass.html`; `--glass`, `--glass-2`, `--well`, `--canvas`, `--blur` | Panels, cards, pop-ups, sign-in card |
| Alert bar | `.abar`, `.abar.on`, `.abar.esc`, `.abar.fresh` | Top of the board |
| Patient card | macro `prow(r, lane)`, `.prow.ln-act`, `.ln-watch`, `.ln-stable`, `.off`, `.fresh`; `.pc-head`, `.pc-score`, `.pc-strip`, `.pc-vit`, `.pc-foot` | A grid of cards (three to a row on a laptop); the lane sets the frame |
| Vital value | `.pv` with `.p0` … `.p3`, `.pna`; label `.pv-l` | Label and unit above; amber when it scores 1 or 2 points, red for 3 |
| Score ring | `.ring.sc-0` … `.sc-3` | Ring colour follows the NEWS2 bands |
| Status pill | `.pill.s-Normal`, `.s-Warning`, `.s-Critical`, `.s-offline`, `.s-NoData` | A dot and a word, never colour alone |
| Ward summary | `.summary.s-ok`, `.s-warn`, `.s-crit`, `.gauge`, `.sum-text`; `ward_summary()` in `app.py` | Ring, headline, short lines |
| Quick action | `.qa`, `.qa-tile.q-urgent`, `.q-alerts`, `.q-export`, `.q-limits` | Icon and one word; the full action is in its label |
| Live box | `.conn`, `.conn.lost`, `.ecg` | Sidebar |
| Pop-up | `.toasts`, `.toast` | Bottom right |
| Monitor strip | `.pc-strip`, `.spark`, `.hb-dot` | The heart rate over the last hour, in each card |
| Vital icons | `ICON` in `_board.html`; colour `--v-hr` … `--v-glu` (all the theme blue) | Heart, drop, gauge, thermometer, hexagon: the shape names the vital, not the colour |
| Vital card | `.vcard.vk-…`, `.pt1` … `.pt3` | Patient page |

## 6. Accessibility (WCAG 2.1 AA)

| Check | Status |
|---|---|
| Text contrast at least 4.5:1 (1.4.3) | Met: every pair above passes, from 4.7:1 |
| Not colour alone (1.4.1) | Met: every coloured value shows its number and has its points in a tooltip; status is a word; the score is a number; each card's frame differs in shape as well as colour (solid, dashed, plain) and says *Act now*, *Watch* or *Stable* in words; a tinted vital also tells screen readers its points; the ward summary says its state in words |
| Focus visible (2.4.7) | Met: a 2 px light-blue ring on every link, button, summary and scrollable region |
| Skip link (2.4.1) | Met: "Skip to content" is the first Tab stop |
| Keyboard (2.1.1) | Met: every patient card, alert and button is reachable with Tab; the patient list scrolls with the arrow keys |
| Names and roles (4.1.2) | Met: each card says "Patient P005, Critical, act now, score 7", each value carries its label and unit, and the board has a heading |
| Status messages (4.1.3) | Met: pop-ups are in an `aria-live` region; the live box and *Saved* in Settings use `role="status"` |
| Pop-up windows (2.1.2, 2.4.3) | Met: Settings and How it works use the browser's own `<dialog>`, so focus stays inside, Esc closes it and focus returns to the button |
| Form labels and errors (3.3.1, 3.3.2) | Met: every field has a label; an empty field is named in words under it and gets the focus |
| Motion (2.3.3) | Met: all animation stops with "reduce motion" |
| **Known gaps** | Tooltips use the `title` attribute, which keyboard users cannot open. The charts are an image with a short text alternative |

## 7. Performance and breakpoints

| Item | Measured (Dr Khan, 5 patients, 2 open alerts) |
|---|---|
| Ward board page | about 84 KB, the two pop-ups included; no external files, no web fonts |
| Live update | about 27 KB every 5 seconds (or 10 or 30), paused while hidden or when paused in Settings |
| Patient page | about 63 KB; its live update about 12 KB every 5 seconds; trend chart about 150 KB once a minute |
| Records | about 85 KB with 100 readings, 41 KB for the alert log; Alert limits about 39 KB; no live updates |
| Sign-in page | about 14 KB |

| Breakpoint | Layout |
|---|---|
| 1500 px wide or more | Full sidebar with words |
| 861 to 1499 px wide | Sidebar of icons |
| At least 1101 px wide and 600 px tall | One screen, no page scrolling; the patients and the right column scroll inside themselves |
| 900 px tall or less (laptops such as 1366 × 768 and 1536 × 864) | Tighter cards, so all five patients fit on one screen |
| Up to 1100 px wide | Summary cards in two rows, the right column under the list, normal page scrolling |

## 8. Walking a reviewer through the design

1. **Cards like a bedside monitor.** Each card reads like the patient's own monitor: the score in the corner, the heart-rate strip, then the five vitals with their icons. It was modelled on real remote-monitoring dashboards, but the frame and the tints only ever mean what to do and how many points.
2. **One page, one job.** The board answers one question, *who needs me now?* Records, Settings and the alert history are one click away in the sidebar, so the board stays uncluttered.
3. **Triage from top to bottom.** The alert bar first, then the patients' cards, most urgent first, framed solid red, dashed amber or plain.
4. **Three colours, one meaning each.** Blue for everything, amber for watch, red for act now. On a quiet ward the screen is all blue, so anything amber or red is something to look at; and it is never colour alone (a word, a number or a frame shape always comes with it).
5. **Two bugs found and fixed in review.** Nothing can cover Acknowledge now that it lives in the alert bar; the parts of a card can no longer collide.
6. **Show less first.** The board shows only what a clinician acts on; *How it works*, *Settings*, the vitals history and the alert log are one click away, and only one pop-up ever shows at a time. Every panel still starts with a title and one line saying what it shows.
7. **A summary in words, without AI.** The ward summary reads like the AI summaries on commercial dashboards, but fixed rules write it from the same numbers as the list, so it can be checked and never invents anything. The quick actions all do something real, and the export is audited.
8. **Measured, not guessed.** Every text colour checked against WCAG 2.1 AA; tints softened where muted text dipped below 4.5:1.

## 9. Roadmap

1. A switch in the top bar between the monochrome themes (blue, teal, warm stone): each is already one file in `docs/themes/`.
2. A shift handover page, printable.
3. Acknowledge with a note, kept in the audit log.
4. Draw the trend charts in the browser instead of sending a picture every minute.
5. Push updates only when something changes (server-sent events).
6. Tooltips that open on keyboard focus too.

## Decisions

- **No React or other front-end framework.** A few pages with live rows; server-rendered Jinja plus a little JavaScript does
  that with no build step, runs offline in Docker, and sends less to the browser.
- **No "AI assistant" card.** The reference has one; Smart Vitals shows only what its model and rules really produce.
- **Remember me is off by default, and capped** at the 60-minute sign-in, because ward computers are shared.
- **The demo note on the sign-in page names the accounts, never the password.** A test checks this.
