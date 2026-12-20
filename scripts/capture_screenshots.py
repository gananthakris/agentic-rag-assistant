"""Capture README screenshots from a running instance.

Usage: uv run --with playwright python scripts/capture_screenshots.py http://127.0.0.1:8000
Set CHROMIUM_PATH to reuse an installed Chromium.
"""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "docs" / "media"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        exe = os.environ.get("CHROMIUM_PATH")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page.goto(BASE)
        page.wait_for_selector("text=Ask about a company policy")
        for q in ["Can I work from Portugal for two weeks?", "I left my laptop on the train"]:
            page.get_by_role("button", name=q).click() if page.get_by_role("button", name=q).count() else None
            if not page.get_by_role("button", name=q).count():
                page.fill("#q", q)
                page.get_by_role("button", name="Ask", exact=True).click()
            page.wait_for_selector(f"h2:has-text('{q}')")
        page.locator("details").first.evaluate("d => d.open = true")
        page.screenshot(path=OUT / "ask.png")

        page.evaluate("localStorage.setItem('role', 'employee')")
        page.reload()
        page.wait_for_selector("text=Ask about a company policy")
        page.get_by_role("button", name="How is severance calculated for a layoff?").click()
        page.wait_for_selector("text=couldn't find")
        page.screenshot(path=OUT / "access-employee.png")
        page.select_option("select", "hr")
        page.get_by_role("button", name="How is severance calculated for a layoff?").click()
        page.wait_for_selector("text=two weeks of base pay")
        page.screenshot(path=OUT / "access-hr.png")

        page.goto(f"{BASE}/quality")
        page.wait_for_selector("text=Every question")
        page.screenshot(path=OUT / "quality.png")
        page.goto(f"{BASE}/policies/expenses")
        page.wait_for_selector("text=Daily limits")
        page.screenshot(path=OUT / "policies.png")
        browser.close()
    print(f"Saved screenshots to {OUT}")


if __name__ == "__main__":
    main()
