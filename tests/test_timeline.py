import json
import re

import pytest

from traceweaver.models import Span
from traceweaver.timeline import render_timeline, timeline_data


def sample():
    return [Span("t", "root", "agent", 1000000000000000000, 1000000000005000000),
            Span("t", "child", "</script><script>window.injected=1</script>", 1000000000001000000,
                 1000000000003000000, parent_span_id="root", status="error")]


def test_offsets_depth_and_safe_json_embedding():
    traces = timeline_data(sample())
    assert traces[0]["duration_ms"] == 5
    assert traces[0]["spans"][1]["offset_ms"] == 1
    assert traces[0]["spans"][1]["depth"] == 1
    html = render_timeline(sample())
    assert "</script><script>window.injected" not in html
    embedded = re.search(r'id="trace-data" type="application/json">(.*?)</script>', html, re.DOTALL)
    assert json.loads(embedded.group(1)) == traces


def test_cycles_and_missing_parent():
    rows = timeline_data([Span("t", "a", "a", 1, 2, parent_span_id="b"),
                          Span("t", "b", "b", 1, 2, parent_span_id="a"),
                          Span("t", "c", "c", 1, 2, parent_span_id="unknown")])[0]["spans"]
    assert [row["relation"] for row in rows] == ["cycle", "cycle", "missing parent"]


def test_browser_filters_and_injection(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    path = tmp_path / "timeline.html"
    path.write_text(render_timeline(sample()), encoding="utf-8")
    with playwright.sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(path.as_uri())
            assert page.locator(".span-row").count() == 2
            assert page.locator("#duration").inner_text() == "5.00 ms"
            page.locator("#errors-only").check()
            assert page.locator(".span-row").count() == 1
            page.locator(".name").click()
            assert '"parent_id": "root"' in page.locator("#detail").inner_text()
            assert page.evaluate("window.injected === undefined")
            page.locator("#search").fill("not found")
            assert page.locator(".span-row").count() == 0
        finally:
            browser.close()
