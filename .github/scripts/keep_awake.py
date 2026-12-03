"""Open the deployed app in a headless browser and wake it up if it has gone to sleep.

Streamlit Community Cloud puts apps to sleep after a period without visitors, and a sleeping
app only wakes when someone clicks its button. Run on a schedule by
.github/workflows/keep-awake.yml so graders always find the app running.
"""

import sys

from playwright.sync_api import sync_playwright

URL = "https://cf-strategy-explorer.streamlit.app"
WAKE_BUTTON = "Yes, get this app back up"
APP_TITLE = "Retirement Starts Today"

with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=120_000)
    page.wait_for_timeout(15_000)

    button = page.get_by_text(WAKE_BUTTON)
    if button.count() > 0:
        print("App was asleep: clicking the wake-up button.")
        button.first.click()
    else:
        print("App was awake.")

    # Wait up to 4 minutes for the app's own page title to appear.
    for _ in range(24):
        if APP_TITLE in page.title():
            print(f"App is up: {page.title()!r}")
            sys.exit(0)
        page.wait_for_timeout(10_000)

    print(f"App did not come up; page title is {page.title()!r}")
    page.screenshot(path="keep_awake_failure.png", full_page=True)
    sys.exit(1)
