# Design system: the Smart Vitals dashboard

How the dashboard looks and behaves, and why. Every colour, component and rule here exists in the code:
the colours in [`dashboard/templates/_theme.html`](../dashboard/templates/_theme.html), the Ward Overview and Patient List in
[`home.html`](../dashboard/templates/home.html) and [`_board.html`](../dashboard/templates/_board.html),
the shared frame in [`base.html`](../dashboard/templates/base.html), the patient page in [`patient.html`](../dashboard/templates/patient.html)
and the sign-in page in [`login.html`](../dashboard/templates/login.html). Screenshots: [`docs/screenshots`](screenshots/README.md).

**Built with:** Flask and Jinja templates, plain CSS and about 90 lines of plain JavaScript. No front-end framework and
no build step, on purpose (see *Decisions* at the end).

## 1. Design goals

| Goal | What it means here | How the design meets it |
|---|---|---|
| **Easy to read** | A clinician sees in 2 seconds who needs help | The Ward Overview shows one selected patient at a time, large and uncluttered (after Joy's reference design); a coloured dot beside every patient's ID says who needs action (red), watching (amber) or nothing (blue). Each vital has its icon, name, unit and change since an hour ago, and is tinted only when it scores NEWS2-inspired points; the score sits in a ring beside the patient. The Patient List keeps one card per patient, most urgent first, the frame saying what to do in shape as well as colour |
| **Simple** | One page, one job, less shown first | The Ward Overview shows only four summary cards, the patient selector, one patient, the open alerts and, on the right, the ward summary and quick actions. Every patient at once is one click away (Patient List); *How it works* and *Settings* open as pop-ups; Alerts and Records are pages in the sidebar (progressive disclosure) |
| **Structured** | Every part is explained the same way | Every panel starts with a title and, where there is one, a link on the right (*View patient list*, *View all alerts*); *How to read a card* (on the Patient List) opens the key |
| **Discoverable** | Nothing important is hidden | The Open alerts summary card, the red dots in the selector, the open alerts list at the top right (each with Acknowledge; the patient's ID opens them), the sidebar count and the bell always agree; a new alert also pops up at the bottom right and makes the tab title blink, without changing the patient on screen |
| **Accessible** | Keyboard, screen reader, colour-vision differences | WCAG 2.1 AA contrast (measured below), focus ring, skip link, labels on every region, a number and a word beside every colour |
| **Standard and unique** | Familiar health-dashboard layout, its own look | The layout of Joy's reference health dashboard (sidebar with Ward Overview and Patient List, welcome header, tinted summary cards, a patient selector, one patient's vitals and chart, recent alerts, a ward summary and quick actions), in one blue, with amber and red kept for patients who need a clinician |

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

**Surfaces.** Joy's chosen look is frosted glass: panels, cards and pop-ups are slightly see-through charcoal with a soft
blur, a thin light edge and a gentle gradient on a canvas with a faint cool glow. Each summary card is tinted with its own colour
(patients blue, Critical red, Warning amber, open alerts red), and so are the act-now and watch cards and the quick actions.
Contrast was measured from the real pixels behind each text, glass included: lowest 4.83:1. Browsers without blur get solid
surfaces. Radii follow one scale: 14 px
panels, 12 px cards, 10 px inner wells, 8 px small controls. It is all in
[`_glass.html`](../dashboard/templates/_glass.html) (the file keeps its old name; it is loaded after every page's own styles)
with its values in `_theme.html`. Red and amber never stand alone: they always come with a word (*Critical*, *Watch*), a
number (the points, the score) or a frame shape (solid, dashed).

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
| NEWS2-inspired points (fixed meaning) | `--p1e`/`--p1-ink` … `--p3e`/`--p3-ink` | 1 point light amber, 2 points amber, 3 points red |
| Trend chart | the `chart-colours` line at the end of `_theme.html` | Read by `app.py`, so the chart always matches the pages |

**One file per theme.** Every colour, the chart's included, is in [`dashboard/templates/_theme.html`](../dashboard/templates/_theme.html).
To change the look, copy a file from [`docs/themes/`](themes/) over it and restart the dashboard: *Monochrome teal* (built on
`#0E4749`) and *Monochrome warm stone* (light, built on `#E9E7E1`) follow the same three-colour rule; *Warm stone*, *Crimson night*
and *Deep teal* are the earlier, more colourful versions.
**Note (checked 4 December 2026):** only *Monochrome blue* defines all the colours the pages use now. The other five were saved before the frosted-glass panels and lack their ten glass values (`--glass`, `--blur`, `--canvas` and others), so they are kept as a record of the palettes tried, not as drop-in themes; adding those ten values from `_theme.html` would make one usable again.

### Measured contrast (WCAG 2.1, minimum 4.5:1 for text)

| Pair | Contrast |
|---|---|
| Body text on a panel | 15.0 |
| Muted text on a panel / a card / an *Act now* card / a *Watch* card / the page | 8.5 / 7.9 / 7.3 / 7.4 / 9.2 |
| Every text on the Ward Overview and Patient List, measured from the real pixels (glass included) | at least 4.74 |
| Links on a panel; white on the blue button | 8.5; 5.7 |
| White on the solid red *Critical* pill | 4.8 |
| Red *Critical* count / amber *Warning* count on a summary card | 6.2 / 8.0 |
| White on the red count badge | 4.8 |
| Normal / Warning / Critical text on its soft pill | 7.0 / 8.5 / 8.8 |
| 1-point / 2-point / 3-point reading on its tint (in the vitals well) | 11.3 / 8.7 / 7.3 |
| Sidebar labels; muted text in the vitals well | 8.4; 8.7 |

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
| Charcoal, glass | Joy compared the blue board with the charcoal-and-crimson one and preferred the charcoal page. Kept: the charcoal page from that one, and blue buttons, the three-colour rule and glass from the blue one, so red still means only *act now* |
| **Charcoal, clinical** | Joy asked for a professional, healthcare-grade finish without a redesign: the glass, blur, gradients and glow were taken out (flat surfaces, one border, one shadow); Inter bundled with one type scale and three weights; urgent cards got a red left edge and Critical a solid red pill; the score is coloured only from the NEWS2 medium band; cleaner charts; cards that adapt to their width. Same layout, colours and features |
| **Glass, kept** | Joy preferred the earlier glass colours to the flat look, so the glass panels, the coloured summary cards, the tinted cards and quick actions and the solid blue menu item came back, with every later improvement kept (Inter, alignment, the open alerts list, the solid Critical pill, the score banding, cards that adapt to their width). A dashed score box now means a vital is missing |
| **Ward Overview** | Joy's reference design: instead of every patient's card at once, a patient selector and one selected patient (status, score, vitals with their change, one vital's chart with tabs), the open alerts with Open and Acknowledge, and the ward summary and quick actions on the right. The cards moved to their own Patient List page. All data still comes from the same API; the alert bar was replaced by the open alerts list |

| Bug found in review | Fix |
|---|---|
| The new-alert pop-up sat at the bottom right, **covering the open alerts and their Acknowledge buttons** | Acknowledge now lives in the open-alerts list at the top of the right column, which nothing covers; the pop-up sits at the bottom right, where it covers nothing you need to click |
| On Stable cards **the temperature and the score ring could collide** when glucose was shown | Every patient card uses the same fixed layout |

### Typography

One typeface, **Inter**, bundled with the dashboard (`dashboard/static/fonts`, SIL Open Font License, licence beside the
files), so every computer shows the same letters, even offline; before this, the pages asked for Inter but never loaded it,
so most Windows laptops quietly showed Segoe UI. The trend charts use the same files. One scale replaces the 21 sizes the
pages had grown: **12 · 13 · 14 · 16 · 18 · 22 · 28 px**, with 12 px the smallest text anywhere (vital labels and units were
11 px). Weights carry the hierarchy:

| Weight | Used for |
|---|---|
| SemiBold (600) | Page and panel headings, patient IDs, the user's name, the big ward statistics |
| Medium (500) | Medical readings, the score, status pills, menu items, buttons, table headings and other labels a clinician acts on |
| Regular (400) | Body text, explanations, times |

Numbers use tabular figures, so columns of readings line up.

## 3. Layout and components

```
┌ sidebar ──────┐┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ ♥ Smart       ││ (DK) Welcome back, Dr Khan                         (?) How it works · 3 Dec · bell 3       │
│   Vitals      ││ ┌ 5 Patients ┐ ┌ 3 Open alerts ┐ ┌ 1 Warning ┐ ┌ 0 Critical ┐  (tinted, with waves)      │
│ Ward Overview ││ ┌ Select patient ───────────── View patient list → ┐ ┌ ⚠ Open alerts 3  View all → ┐ │
│ Patient List  ││ │ (● P001) (● P003) [● P004] (● P005) (● P006)      │ │ ● P001       [Acknowledge]  │ │
│ Alerts 3      ││ ├ P004 [Warning] 1 alert waiting        Score (3) ──┤ │   Escalated · Heart rate …  │ │
│ Records       ││ │ Age 61 y · Hypertension · Medium risk             │ │ ● P004       [Acknowledge]  │ │
│ Settings      ││ │ [HR 82 ↑8] [SpO2 –] [BP 175/101 ↑3] [Temp] [Glu]  │ │   escalates in 3:06 · SpO2 …│ │
│ Log out       ││ │ [Heart rate|BP|SpO2|Temp]           [1h|6h|12h]   │ ├ Ward summary ───────────────┤ │
│               ││ │ ~~~~~~~~~~~ trend chart, UTC ~~~~~~~~~~~~~~~~~~~  │ │ 5 patients · 3 need action  │ │
│ ● Device feed ││ └───────────────────────────────────────────────────┘ ├ Quick actions ──────────────┤ │
│   connected   ││                                                       │ Open P004 · History · CSV   │ │
└───────────────┘└────────────────────────────────────────────────────────────────────────────────────┘
```

| Part | What it shows |
|---|---|
| **Sidebar** | The heart logo, *Smart Vitals · Health Monitoring System*, the pages (Ward Overview, Patient List, Alerts with its count, Records, Settings, Audit log for admins, Log out), and at the bottom the **Device feed connected** box with a heartbeat line; it says *Live · updated 20:55:35* and turns red if updates stop |
| **Header** | The user's initials, *Welcome back,* the name, and their role and organisation (*Clinician · MedLink Community Health Trust*); on the right the date and time and the notifications bell |
| **Summary cards** | Patients (and sensors streaming), Open alerts, Warning, Critical, in the reference's order: the number, the name, one line. Each tinted in its own colour, with an icon and a soft wave along the bottom; a card at 0 is paler |
| **Patient selector** | Every patient's ID as a button, in ID order, with a dot: red act now (Critical, or an alert waiting), amber watch, blue stable, grey sensor offline. The selected one is solid blue. One click changes the panel below at once, without a reload; the choice is kept in the address (`?p=`) |
| **Selected patient** | The ID, the model's decision (the pill), alerts waiting, age, conditions, risk and how long ago the last reading came; the NEWS2-inspired score in a ring (dashed when a vital is missing); the five vitals, each with its change since about an hour ago ("missing now" when the latest reading lacks it; *not monitored* for glucose without diabetes); one vital's trend chart with tabs and 1, 6 or 12 hours, redrawn once a minute; *Full record and history* opens the patient page |
| **Open alerts** | At the top of the right column, so they are on a laptop's first screen. Every open alert, oldest first, two short lines: a dot (red, amber once escalated), the patient (a link that selects them) and **Acknowledge**; then the escalation countdown or *Escalated*, and the reason (cut with … if long; the whole reason is in the row's tooltip and on the Alerts page) |
| **Patient List** | *Most urgent first. Click a patient to monitor them on the Ward Overview.* One card per patient, three to a row; a short last row widens to fill the panel (5 patients = 3 + 2 wide). A card selects that patient on the Ward Overview |
| **Ward summary** | Written from the live readings by fixed rules (no AI). Total patients and how many need action, then one line for every patient who needs action or watching (six lines at most, then "and N more"), each with a dot in its colour |
| **Quick actions** | Four tiles: Open (the patient at the top of the list), Alert history, **Export CSV** (the list as a CSV file: the same patients as the board, written to the audit log, no caching, and a cell that starts with = + - or @ is made safe so a spreadsheet cannot run it) and **Alert limits** (the Settings page). Clinicians and admins only |
| **How it works** (pop-up) | From the header, or *How to read a card* above the patients. Four numbered ideas: every reading gets points (with the 1, 2, 3 point tints), the model makes the decision, never below the points rule (the three pills), cards are sorted by what to do (the three frames), and alerts reach a person and are followed up (escalation after 5 minutes, all audited) |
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
| Live update | The Ward Overview and Patient List fetch their new HTML every 5 seconds (or 10 or 30, or paused, from Settings), and at once when a patient, vital or range is chosen; keyboard focus stays where it was, and the chart image is kept until its minute is up. The patient page fetches its latest reading on the same interval and its chart every minute. All pause while the tab is hidden |
| New alert | **One pop-up at a time**, at the bottom right where it covers nothing you need, for 15 seconds (or until closed), with *Open patient*. The patient's button and alert row pulse; the tab title blinks "New alert: P005"; the bell and sidebar counts go up. The patient on screen does not change |
| Escalation countdown | Ticks every second on each open alert; amber when escalated to the admins |
| Acknowledge | One click from the open alerts on the Ward Overview, the Alerts page or the patient page; the dashboard comes back to where you were, the same patient still selected |
| Remember me | Off by default (shared ward computers). Ticked, the sign-in survives closing the browser, but never longer than the API's 60-minute sign-in |
| Tooltips | Hover a value for its name, unit and points; the ring for what the score means; a patient's details line for the full list of conditions |
| Motion | The pop-up slides in, a new alert's patient and row pulse, and the last point of each heart-rate line on the Patient List beats. All motion stops for people who ask for reduced motion |

## 5. Component library

| Component | Class or macro | Notes |
|---|---|---|
| Summary card | `.kpi.k-patients`, `.k-crit`, `.k-warn`, `.k-alert`, `.zero`; macro `wave()` | Tint, icon, number, line, wave |
| Panel top | `.sec-head` (title `h2`, one line `p`, optional link) | The same on every panel |
| Pop-up window | `dialog.dlg`, `.dlg-head`, `.seg`, `.switch`, `.how`; `SV` (settings) in `base.html` | Settings and How it works; Esc or a click outside closes it |
| Surfaces | `_glass.html`; `--canvas`, `--glass`, `--glass-2`, `--glass-line`, `--glass-edge`, `--blur`, `--well` | Frosted glass panels and cards; each summary card tinted with its own colour; solid surfaces where blur is not supported |
| Type | `_type.html`; bundled Inter (`dashboard/static/fonts`, SIL Open Font License); `--fs-xs` … `--fs-2xl` | Loaded last on every page |
| Patient selector | `.pills`, `.pick.ln-act`, `.ln-watch`, `.ln-stable`, `.off`, `.on`; `data-pick` | A dot and the ID; solid blue when selected |
| Selected patient | `.pview`, `.pv-head`, `.pv-score` (ring), `.pv-vitals` with `.vt.p0` … `.p3`, `.pv-tools` (`.tab`), `img.vchart`; `selected()` in `app.py`; `draw_one()` | The vitals reflow 5, 3 + 2, 2 or 1 to a row by the panel's own width |
| Patient card | macro `prow(r, lane)`, `.prow.ln-act`, `.ln-watch`, `.ln-stable`, `.off`, `.fresh`; `.pc-head`, `.pc-score`, `.pc-strip`, `.pc-vit`, `.pc-foot` | A grid of cards (three to a row on a laptop); the lane sets the frame |
| Vital value | `.pv` with `.p0` … `.p3`, `.pna`; label `.pv-l` | Label and unit above; amber when it scores 1 or 2 points, red for 3 |
| Score box and ring | `.pc-score.sc-0` … `.sc-3`, `.ring` | No colour in the NEWS2 low band (1 to 4); amber in the medium band (5 or 6, or 3 points in one vital); red at 7 or more |
| Status pill | `.pill.s-Normal`, `.s-Warning`, `.s-Critical`, `.s-offline`, `.s-NoData` | A dot and a word, never colour alone; *Critical* is the one solid red pill, so it is found first |
| Ward summary | `.summary.s-ok`, `.s-warn`, `.s-crit`, `.ws-stats`, `.ws-lines .lv-crit`, `.lv-warn`; `ward_summary()` in `app.py` | Two numbers, then one line for every patient who needs action or watching |
| Open alerts | `.alist`, `.al-row`, `.al-row.esc`, `.al-row.sel`; from the same `banner` data as the summary card and badges | Every open alert, oldest first, two lines each, with Acknowledge; at the top of the right column |
| Quick action | `.qa`, `.qa-tile.q-urgent`, `.q-alerts`, `.q-export`, `.q-limits` | Icon and one word; the full action is in its label |
| Live box | `.conn`, `.conn.lost`, `.ecg` | Sidebar |
| Pop-up | `.toasts`, `.toast` | Bottom right |
| Monitor strip | `.pc-strip`, `.spark`, `.hb-dot` | The heart rate over the last hour, in each card |
| Vital icons | `ICON` in `_board.html`; colour `--v-hr` … `--v-glu` (all the theme blue) | Heart, drop, gauge, thermometer, hexagon: the shape names the vital, not the colour |
| Vital card | `.vcard.vk-…`, `.pt1` … `.pt3` | Patient page |

## 6. Accessibility (WCAG 2.1 AA)

| Check | Status |
|---|---|
| Text contrast at least 4.5:1 (1.4.3) | Met: every pair above passes, from 4.8:1. An automated check of every piece of text on seven pages (1,893 in all, each against the background it actually sits on) found none below 4.83:1 |
| Not colour alone (1.4.1) | Met: every coloured value shows its number and has its points in a tooltip; status is a word; the score is a number; each card's frame differs in shape as well as colour (solid, dashed, plain) and says *Act now*, *Watch* or *Stable* in words; a tinted vital also tells screen readers its points; the ward summary says its state in words |
| Focus visible (2.4.7) | Met: a 2 px light-blue ring on every link, button, summary and scrollable region |
| Skip link (2.4.1) | Met: "Skip to content" is the first Tab stop |
| Automated check (2 Dec) | Seven pages: every link, button and field has a name; every image has a text alternative; headings never skip a level; one `main` and `lang="en"` on each; all 213 controls reached with Tab show a focus ring |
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
| Ward Overview / Patient List | about 89 / 90 KB, the two pop-ups included; no external files |
| Fonts | Inter, three weights, about 167 KB in all, bundled with the dashboard and cached after the first page |
| Live update | about 19 KB every 5 seconds (or 10 or 30), paused while hidden or when paused in Settings; the overview's one-vital chart about 50 KB once a minute |
| Patient page | about 63 KB; its live update about 12 KB every 5 seconds; trend chart about 230 KB once a minute (150 dpi, sharp on high-resolution screens) |
| Records | about 85 KB with 100 readings, 41 KB for the alert log; Alert limits about 39 KB; no live updates |
| Sign-in page | about 14 KB |

| Breakpoint | Layout |
|---|---|
| 1500 px wide or more | Full sidebar with words |
| 861 to 1499 px wide | Sidebar of icons |
| At least 1101 px wide | The main column and the right column side by side; the page scrolls normally |
| 900 px tall or less (laptops such as 1366 × 768 and 1536 × 864) | Tighter panels, so the selected patient and its chart fit on one screen |
| Up to 1100 px wide | Summary cards in two rows, the right column under the main column |
| Selected patient under 940 / 600 / 340 px wide (container query) | The five vitals 3 + 2 / two a row, blood pressure across the row / one a row; on the Patient List, a panel under 830 px shows two cards a row |
| A card under 310 px / 280 px / 266 px wide (container query) | Readings 16 px with tighter cells / the small label icons hidden / readings 14 px (the smallest phones), so no reading runs into the next |
| Up to 860 px wide | The sidebar becomes a row of tabs that scrolls sideways |
| Up to 760 px wide | Summary cards one a row; each open alert takes two lines |
| Alignment | The four summary cards share the columns below them: three over the patients, the last exactly over the right column, at every desktop width |
| Checked | 92 screen sizes from 320 to 2560 px wide, for every patient on the Ward Overview and for the Patient List (552 in all): no reading or label overflows and the page never scrolls sideways |

## 8. Walking a reviewer through the design

1. **Cards like a bedside monitor.** Each card reads like the patient's own monitor: the score in the corner, the heart-rate strip, then the five vitals with their icons. It was modelled on real remote-monitoring dashboards, but the frame and the tints only ever mean what to do and how many points.
2. **One page, one job.** The Ward Overview answers *who needs me now?* with one patient at a time; every patient at once, Records, Settings and the alert history are one click away in the sidebar, so the overview stays uncluttered.
3. **Triage from top to bottom.** The summary cards first, then the coloured dots in the patient selector, the selected patient, and, at the top right, the open alerts with Acknowledge.
4. **Three colours, one meaning each.** Blue for everything, amber for watch, red for act now. On a quiet ward the screen is all blue, so anything amber or red is something to look at; and it is never colour alone (a word, a number or a frame shape always comes with it).
5. **Two bugs found and fixed in review.** Nothing can cover Acknowledge now that it lives in the open-alerts list; the parts of a card can no longer collide.
6. **Show less first.** The board shows only what a clinician acts on; *How it works*, *Settings*, the vitals history and the alert log are one click away, and only one pop-up ever shows at a time. Every panel still starts with a title and one line saying what it shows.
7. **A summary in words, without AI.** The ward summary reads like the AI summaries on commercial dashboards, but fixed rules write it from the same numbers as the list, so it can be checked and never invents anything. The quick actions all do something real, and the export is audited.
8. **Measured, not guessed.** Every text colour checked against WCAG 2.1 AA; tints softened where muted text dipped below 4.5:1.

## 9. Roadmap

1. A switch in the top bar between the monochrome themes (blue, teal, warm stone): each is already one file in `docs/themes/` (teal and warm stone first need the ten glass values; see *One file per theme*).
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
