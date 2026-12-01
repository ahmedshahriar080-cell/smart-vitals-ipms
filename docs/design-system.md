# Design system: the Smart Vitals dashboard

How the dashboard looks and behaves, and why. Every colour, component and rule here exists in the code:
the colours in [`dashboard/templates/_theme.html`](../dashboard/templates/_theme.html), the layout in
[`dashboard/templates/home.html`](../dashboard/templates/home.html) and [`_board.html`](../dashboard/templates/_board.html),
and the shared parts in [`base.html`](../dashboard/templates/base.html). Screenshots: [`docs/screenshots`](screenshots/README.md).

**Built with:** Flask and Jinja templates, plain CSS and about 90 lines of plain JavaScript. No front-end framework and
no build step, on purpose (see *Decisions* at the end).

## 1. Design goals

| Goal | What it means here | How the design meets it |
|---|---|---|
| **Clarity** | A clinician sees in 2 seconds who needs help | Patients sorted into three lanes by what to do next (Act now, Watch, Stable). Cards are plain; colour appears **only** where something is wrong |
| **Discoverability** | Nothing important is hidden | Open alerts are always in the side panel; a new alert pops up in the corner and makes the tab title blink; "How to read a card" is one click away |
| **Accessibility** | Usable by keyboard, screen reader and people with colour-vision differences | WCAG 2.2 AA contrast (measured below), visible focus ring, skip link, labels on every region, numbers and words beside every colour |
| **Responsive** | Works on a laptop and a large ward screen | One screen with no page scrolling from 1101 px wide and 600 px tall; below that the board stacks into one column |

## 2. Colour system

### Tokens

All colours are CSS custom properties in `_theme.html`, so a theme is one block of values.

| Role | Tokens | Used for |
|---|---|---|
| Neutral | `--bg`, `--surface`, `--surface-2`, `--line`, `--line2` | Page, cards, inner boxes, borders |
| Text | `--ink`, `--muted` | Main text, labels and supporting text |
| Primary (accent) | `--accent`, `--strong`, `--on-strong`, `--grad` | Patient IDs, links, the main button, the active menu item (blue to purple), the focus ring |
| Vital identity | `--v-hr`, `--v-spo2`, `--v-bp`, `--v-temp`, `--v-glu` | Each vital's icon, label and mini trend line: pink, sky, indigo, purple, teal. Never red, amber or green, so a vital's own colour cannot be mistaken for an alarm |
| Status (fixed meaning) | `--ok`, `--warn`, `--crit`, `--off` | Normal, Warning, Critical, offline |
| NEWS2-style points (fixed meaning) | `--p1e`/`--p1-ink`, `--p2e`/`--p2-ink`, `--p3e`/`--p3-ink` | A vital that scores 1, 2 or 3 points: yellow, orange, red |

**Rule:** the status and points colours carry meaning, so every theme keeps them. A theme only changes the neutrals and the accent.

### The theme in use: Night blue, measured

| Pair | Contrast |
|---|---|
| Body text on the page | 17.2 |
| Body text on a card | 15.8 |
| Muted text on a card | 7.0 |
| Accent (IDs, links) on a card | 7.4 |
| White on the main button | 5.5 |
| White on the active menu item (its blue end) | 5.2 |
| Critical red / Warning amber / Normal green on a card | 6.4 / 10.6 / 9.2 |
| Vital labels: pink, sky, indigo, purple, teal | 6.7, 8.3, 5.9, 6.7, 9.5 |

Measuring found that white text on the first, brighter blue was only 3.8:1, below the 4.5:1 minimum, so the button and menu blue were darkened until both passed.

### Three earlier dark themes, measured

Contrast ratios worked out with the WCAG 2.2 formula (minimum 4.5:1 for normal text, AA).

| Pair | A Midnight | B Graphite | C Indigo |
|---|---|---|---|
| Body text on the page | 16.0 | 16.4 | 16.0 |
| Body text on a card | 14.5 | 15.2 | 14.8 |
| Muted text on a card | 6.1 | 6.4 | 6.2 |
| Accent (IDs, links) on a card | 9.6 | 14.3 | 8.0 |
| Button text on the button | 9.3 | 16.1 | 8.7 |
| Critical red on a card | 6.3 | 6.4 | 6.5 |
| Warning amber on a card | 10.4 | 10.6 | 10.7 |
| Normal green on a card | 9.0 | 9.2 | 9.3 |
| 1-point yellow number on a card | 13.2 | 13.4 | 13.6 |
| 3-point red number on a card | 9.2 | 9.3 | 9.4 |

Every pair passes **AA**. Most also pass **AAA** (7:1); muted text and critical red sit between 6.1 and 6.5. Screenshots: `colour_A_midnight.png`,
`colour_B_graphite.png`, `colour_C_indigo.png`.

Night blue replaced them after a review against two real health dashboards: it keeps their deep navy and blue-to-purple glow.

**Why dark:** it looks like a hospital bedside monitor, the warning colours stand out more, and it is easier on the eyes on night shifts.
A light "day shift" theme is on the roadmap; it needs only a second block of values in `_theme.html`.

## 3. Layout and components

```
┌ sidebar ─┐┌ Welcome back, Dr Khan                                   📅 Tue, 1 Dec 2026 · 12:55   🔔 9   (DK) ┐
│  ♥ logo  ││ Ward board                                                                 Live · updated 12:55:38 │
│ Ward     ││ ┌ Patients 8 ───┐ ┌ Critical now 1 ┐ ┌ Warning 0 ────┐ ┌ Open alerts 8 ─┐                         │
│ board    ││ └───────────────┘ └────────────────┘ └───────────────┘ └────────────────┘                         │
│ Alerts 9 ││ ┌ Act now ──────┐ ┌ Watch ────────┐ ┌ Stable ───────┐ ┌ Open alerts ───────┐                     │
│ Log out  ││ │ card          │ │               │ │ small card    │ │ P003 needs ...     │                     │
│          ││ │ card (scrolls)│ │               │ │ small card    │ │ How to read a card │                     │
│Connected ││ └───────────────┘ └───────────────┘ └───────────────┘ └────────────────────┘ pop-up for a new ▸   │
└──────────┘└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

| Part | What it shows |
|---|---|
| **Sidebar** | The heart logo, the pages with icons (Ward board, Alerts with its count, Audit log for admins, Log out), and a *Connected · last sync* box that turns red if the live updates stop. On a laptop (861 to 1499 px wide) it shrinks to icons only |
| **Header** | *Welcome back, Dr Khan*, today's date and time, the notifications bell with its count, the user's initials |
| **Summary cards** | Patients (with a bar of the whole ward and the sensors streaming), Critical now, Warning, Open alerts. Each has an icon with a soft glow; a card turns grey when its number is 0 |
| **Right panel** | *Open alerts*: each with its reasons, a countdown to escalation, Open chart and Acknowledge. *How to read a card* |
| **Lanes** | Act now (Critical, or an alert nobody has acknowledged), Watch (Warning, or a rejected reading), Stable. Urgency reads from left to right |
| **Patient card** | ID, risk group, age and conditions; the score ring; five vitals as big numbers with a coloured line under any vital that scores points; a live heart-rate line whose end dot beats at the patient's heart rate; the model's decision; time of the last reading; open alerts |
| **Small card** | Stable patients in one line: ID, risk, four vitals, score ring |
| **Patient page** | Vital cards (an icon in the vital's own colour, the value, the change from an hour ago, what the points mean, a glowing mini trend line), the trend chart beside a *Health status* panel, then the recent readings beside the patient's alerts; all updated live |
| **Charts** | On the patient page: one panel per vital, the NEWS2-style bands behind the line, alert times as red lines, the patient's own limits as dotted lines. Drawn on the server with matplotlib, in the theme's colours |
| **Sign-in page** | The heart logo, what the system does with a worked example, and the form. An empty field gets a message under it, linked to the field (`aria-describedby`) and announced; the field turns red and gets the focus. The password can be shown or hidden; Caps Lock is pointed out; the button reads *Signing in…* so it cannot be pressed twice; after a wrong password the username is kept and the cursor goes to the password |
| **Empty states** | "Nobody needs action right now.", "Nobody to watch right now.", "No open alerts: every alert has been acknowledged." An empty lane is a good sign, so it says so plainly |

**Typography:** Segoe UI Variable, then Inter, then the system font: no web-font download. Numbers use tabular figures so
they line up. Sizes: page title 24 px, card ID 17 px, vital values 18 px, labels 10 to 12.5 px. Two weights for text
(500 and 700) and 750 to 800 for numbers.

## 4. Interaction patterns

| Pattern | Behaviour |
|---|---|
| Live update | The board fetches only its cards every 5 seconds; the patient page its latest reading every 5 seconds and its chart every minute. Both pause while the tab is hidden and say "Connection lost · retrying" if the API stops |
| New alert | A pop-up slides in at the bottom right for 15 seconds, the tab title blinks "New alert: P005", and the bell's count goes up |
| Escalation countdown | Ticks every second on each open alert; the alert turns amber when it has been escalated to the admins |
| Acknowledge | One click from the side panel or the patient page; the dashboard comes back to where you were |
| Tooltips | Hover a vital for its points, the ring for what the score means, a lane title for its rule |
| Micro-interactions | Cards lift by 1 px on hover; a Critical card glows slowly; the heart-line dot beats; all motion stops for people who ask for reduced motion |

## 5. Component library

Components are CSS classes and two Jinja macros, named for what they are.

| Component | Class or macro | Notes |
|---|---|---|
| Button | `.btn`, `.btn.small`, `.go` (sign in) | One main button per form; *Signing in…* while it works |
| Text field with message | `.field`, `.msg`, `aria-invalid` | The message is linked with `aria-describedby` |
| Show password | `.eye` | `aria-pressed` and a label that says *Show* or *Hide password* |
| Status word | `.state.t-Normal`, `.t-Warning`, `.t-Critical`, `.t-off` | A dot and a word, never colour alone |
| Pill (other pages) | `.pill.s-…` | Status on the Alerts and patient pages |
| Risk group | `.lvl.r-1`, `.r-2`, `.r-3` | A coloured dot and Low, Medium or High |
| Score ring | `.ring.sc-0` … `.sc-3`, `.ring.small` | Ring colour follows the NEWS2 bands |
| Vital value | `.vv.p0` … `.p3`, `.vv.pna` | Label, value, and a coloured underline for points |
| Patient card | macro `bed(r)`, class `.card` | Full card |
| Small card | macro `mini(r)`, class `.mini` | Stable patients |
| Stat box | `.stat.k-crit`, `.k-warn`, `.k-ok`, `.k-off` | Ward pulse |
| Alert item | `.al`, `.al.esc` | Side panel |
| Pop-up | `.toast` | New alerts |
| Panel | `.panel`, `.panel-head` | Other pages |
| Theme tokens | `--bg`, `--surface`, `--accent` … | `_theme.html` |

## 6. Accessibility (WCAG 2.2 AA)

| Check | Status |
|---|---|
| Text contrast at least 4.5:1 (1.4.3) | Met: every pair above passes, from 6.1:1 |
| Not colour alone (1.4.1) | Met: every coloured vital also shows its number and has its points in a tooltip; status is a word; the ring shows the score as a number |
| Focus visible (2.4.7) | Met: a 2 px accent ring on every link, button, summary and scrollable region |
| Skip link (2.4.1) | Met: "Skip to content" is the first Tab stop |
| Keyboard (2.1.1) | Met: every card, alert, button and lane is reachable with Tab; lanes and the alert list scroll with the arrow keys |
| Names and roles (4.1.2) | Met: each card says "Patient P005, Critical"; lanes, the alert list and the ward pulse have labels |
| Status messages (4.1.3) | Met: pop-ups are in an `aria-live` region; saved and refused messages use `role="status"` |
| Form labels (3.3.2) | Met: the sign-in and limits forms have labels |
| Error identification (3.3.1) | Met: an empty or wrong field is named in words under it, marked `aria-invalid`, and gets the focus |
| Motion (2.3.3) | Met: all animation stops with "reduce motion" |
| Page language and titles (3.1.1, 2.4.2) | Met: `lang="en"`; every page has its own title |
| **Known gaps** | Tooltips use the `title` attribute, which keyboard users cannot open. The charts are an image with a short text alternative, so a screen-reader user cannot read the values; the Alerts page lists each alert's readings as text |

## 7. Deliverables

- This specification.
- The prototype is the running system itself: `docker compose up --build`, then `localhost:8000`.
- Screenshots 01 to 07 of the running system, taken automatically by `python -m tools.screenshots`, and the three colour options.

## 8. Performance and breakpoints

| Item | Measured |
|---|---|
| Ward board page | about 63 KB with 8 patients and 10 open alerts; no external files, no web fonts |
| Live update | about 24 KB every 5 seconds (8 patients, 10 open alerts), paused while hidden |
| Patient page | about 49 KB; its live update (vital cards, health status, recent readings) about 10 KB every 5 seconds; trend chart about 150 KB once a minute |
| JavaScript | about 90 lines, no libraries |

| Breakpoint | Layout |
|---|---|
| 1500 px wide or more | Full sidebar with words |
| 861 to 1499 px wide | Sidebar of icons only, so the page gets the room |
| At least 1101 px wide and 600 px tall | One screen, no page scrolling; long lanes and the alert list scroll inside themselves |
| Up to 1100 px wide | Summary cards in two rows, lanes stacked, cards in a grid, normal page scrolling; up to 860 px the sidebar becomes a row at the top |
| Patient role | Their own cards only, in a grid |

## 9. Roadmap

1. A light "day shift" theme with a switch in the top bar.
2. A shift handover page, printable.
3. Acknowledge with a note ("Gave oxygen, recheck in 15 minutes"), kept in the audit log.
4. Draw the trend charts in the browser from the readings, instead of sending a picture every minute.
5. Push updates only when something changes (server-sent events) instead of asking every 5 seconds.
6. Tooltips that open on keyboard focus too.

## Decisions

- **No React or other front-end framework.** The dashboard is a few pages with live cards; server-rendered Jinja plus a little
  JavaScript does that with no build step and no extra dependencies, runs offline in Docker, and sends less to the browser.
  A framework would be worth it for a much larger, more interactive app.
- **Dark first.** See section 2.
- **Colour only where something is wrong.** A screen where everything is coloured hides the one thing that matters.
