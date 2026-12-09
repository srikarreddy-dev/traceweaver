"""Chromium checks of the generated static portfolio site."""
from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto((args.directory.resolve() / "index.html").as_uri())
            assert page.locator("#traces").inner_text() == "2"
            assert page.locator("#spans").inner_text() == "5"
            assert page.locator("#baseline").inner_text() == "100%"
            assert page.locator("#candidate").inner_text() == "66.7%"
            assert "FAIL" in page.locator("#gate").inner_text()
            assert "citation" in page.locator("#regression").inner_text()
            assert page.locator("#bench-check").inner_text() == "PASS"
            frame = page.frame_locator("iframe")
            frame.locator("#trace-select").select_option("1")
            frame.locator("#errors-only").check()
            assert frame.locator(".span-row").count() == 2
            frame.locator("#search").fill("crm.lookup_invoice")
            assert frame.locator(".span-row").count() == 1
            frame.locator(".name").click()
            assert "tool-002" in frame.locator("#detail").inner_text()
            assert not errors, errors
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            print("Demo Chromium checks passed: metrics, regression, benchmark, waterfall, search, mobile.")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
