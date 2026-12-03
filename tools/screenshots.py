"""Take the evidence screenshots 01 to 07 of the running system, with the right names, in one go.

The system must be running first (docker compose up --build, or the three terminals), with the simulator
streaming for a few minutes so there are readings, alerts and sensor problems to show.

Run:  pip install playwright          (once)
      python -m tools.screenshots      (saves into docs/screenshots/)

It opens the dashboard in Microsoft Edge or Google Chrome (already on the laptop, so nothing big to download),
logs in as the right person for each screenshot and saves:
  01_ward_board.png         the Ward Overview (dr_khan)                               R1, R2, R4, T1
  02_patient_trends.png     the trend charts of a patient with an open alert         R6, R8, T5, T6
  03_alerts.png             the Alerts page (dr_khan)                                 R4, T3
  04_access_refused.png     dr_khan opening dr_obi's patient P002: refused           R5, T4
  05_limits_saved_P004.png  the SpO2 alert limits dr_khan saved for P004 only           R10, T11
  06_audit_log.png          the audit log showing that change (admin)                R5, R10, T11
  07_sensor_problems.png    the sensor problems the system caught for a patient      R9, T7, T8, T9
Screenshots 08 (tests passing) and 11 (door check) are of the terminal: take those with Windows + Shift + S.
The password is read from .env (DEMO_PASSWORD) and never printed.
"""
import argparse
import getpass
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots"


def demo_password():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DEMO_PASSWORD="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("DEMO_PASSWORD") or getpass.getpass("Demo password (DEMO_PASSWORD in .env): ")


def open_browser(p):
    for channel in ("msedge", "chrome"):                     # the browsers already on the laptop
        try:
            return p.chromium.launch(channel=channel)
        except Exception:
            pass
    try:
        return p.chromium.launch()                           # Playwright's own browser, if it was installed
    except Exception:
        sys.exit("No browser found. Install Edge or Chrome, or run:  python -m playwright install chromium")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:8000", help="the dashboard's address")
    args = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Playwright is not installed. Run:  pip install playwright")
    password, base = demo_password(), args.url.rstrip("/")
    OUT.mkdir(parents=True, exist_ok=True)
    saved = []

    with sync_playwright() as p:
        browser = open_browser(p)

        def login(username):
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            try:
                page.goto(base + "/login")
            except Exception:
                sys.exit(f"Cannot open {base}. Is the system running? (docker compose up --build)")
            page.fill("#username", username)
            page.fill("#password", password)
            page.click("button[type=submit]")
            page.wait_for_load_state()
            if "/login" in page.url:
                sys.exit(f"Could not log in as {username}: check DEMO_PASSWORD in .env")
            return page

        def save(page, name, **kw):
            page.screenshot(path=str(OUT / name), **kw)
            saved.append(name)
            print("saved", name)

        def part(page, heading, name):
            """Save only the panel whose heading starts with `heading`, so the picture is not one long page."""
            panel = page.locator("section.panel", has=page.locator("h2", has_text=heading)).first
            if panel.count():
                panel.scroll_into_view_if_needed()
                panel.screenshot(path=str(OUT / name))
                saved.append(name)
                print("saved", name)
            else:
                save(page, name)

        # 01 to 04 as dr_khan
        page = login("dr_khan")
        page.wait_for_timeout(6000)                          # one live update, so the clock is moving
        page.wait_for_function("() => { const i = document.querySelector('img.vchart'); return !i || (i.complete && i.naturalWidth > 0); }")
        size = page.viewport_size
        for _ in range(3):                                   # a taller window can change the layout, so measure again
            page.set_viewport_size({"width": size["width"], "height": max(size["height"], page.evaluate("document.documentElement.scrollHeight"))})
            page.wait_for_timeout(300)
        save(page, "01_ward_board.png")                      # the whole Ward Overview in one window (a full-page capture leaves the sidebar short)
        page.set_viewport_size(size)
        data = json.loads(page.evaluate("fetch('/monitor/data').then(r => r.text())"))
        ids = [x["id"] for x in data["patients"]]
        alerting = [a["pid"] for a in data.get("alerts", [])]
        pick = alerting[0] if alerting else ids[0]           # the most interesting patient: one with an open alert
        page.goto(f"{base}/patient/{pick}")
        page.wait_for_load_state("networkidle")
        part(page, "Vitals trend", "02_patient_trends.png")             # just the trend charts, not the whole long page
        page.goto(base + "/alerts")
        save(page, "03_alerts.png")
        page.goto(base + "/patient/P002")
        save(page, "04_access_refused.png", clip={"x": 0, "y": 0, "width": 1440, "height": 360})

        # 07: the patient (of the first 12) with the most different kinds of sensor problem caught
        best, most = ids[0], -1
        for pid in ids[:12]:
            page.goto(f"{base}/patient/{pid}")
            panel = page.locator("section.panel", has_text="Sensor problems handled")
            kinds = {t.split(":")[0] for t in panel.locator(".tag").all_inner_texts()} if panel.count() else set()
            if len(kinds) > most:
                best, most = pid, len(kinds)
        page.goto(f"{base}/patient/{best}")
        page.wait_for_load_state("networkidle")
        panel = page.locator("section.panel", has_text="Sensor problems handled").first
        if panel.count():                                    # just that part of the page, so it is easy to read
            panel.screenshot(path=str(OUT / "07_sensor_problems.png"))
            saved.append("07_sensor_problems.png")
            print(f"saved 07_sensor_problems.png ({best})")
        else:
            save(page, "07_sensor_problems.png", full_page=True)
        page.close()

        # 05: dr_khan saves SpO2 alert limits for P004 only
        page = login("dr_khan")
        page.goto(base + "/patient/P004")
        page.fill('input[name="spo2.crit_low"]', "90")
        page.fill('input[name="spo2.warn_low"]', "94")
        page.locator('form[action$="/thresholds/P004"] button').click()
        page.wait_for_load_state()
        flash = page.locator(".flash").first
        if flash.count():
            print("  the dashboard says:", flash.inner_text())
        part(page, "Alert limits for", "05_limits_saved_P004.png")   # just the limits table, with the saved values
        page.close()

        # 06: the audit log, as admin
        page = login("admin")
        page.goto(base + "/admin")
        save(page, "06_audit_log.png")
        page.close()
        browser.close()

    print(f"\n{len(saved)} screenshots saved in {OUT}")
    print("Now take 08 (python -m pytest) and 11 (python -m tools.try_the_doors) from the terminal with Windows + Shift + S.")


if __name__ == "__main__":
    main()
