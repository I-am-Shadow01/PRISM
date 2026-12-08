"""Exercise the evidence UI against the real local export or published site."""
import argparse
import json
import os
from urllib.parse import urljoin
from urllib.request import urlopen
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading

from playwright.sync_api import sync_playwright


def run(base, require_original=False, require_history=False):
    with urlopen(urljoin(base, "api/events.json"), timeout=15) as rsp:
        snapshot = json.load(rsp)
    events = snapshot["events"]
    multi = next((e for e in events if e.get("evidence", {}).get("comparison")
                  and len(e["evidence"]["records"]) > 1), None)
    with sync_playwright() as p:
        chrome = os.getenv("PRISM_CHROME")
        browser = p.chromium.launch(executable_path=chrome or None)
        for width in (390, 1440):
            page = browser.new_page(viewport={"width": width, "height": 844})
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(base, wait_until="domcontentloaded")
            page.locator("#feed article").first.wait_for(timeout=15000)
            page.locator(".reviewed-entry a[href=\"evidence-meta-australia.html\"]").click()
            assert "1.536" in page.locator("h1").inner_text()
            assert page.locator("main a[href*='about.fb.com']").count() >= 2
            assert page.locator("main a[href*='esafety.gov.au']").count() >= 2
            assert page.locator("ol time").count() == 3
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            page.goto(urljoin(base, "compare.html"), wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('#evidence-tally').textContent.includes('เรื่อง')")
            if require_original:
                assert page.locator(".desk-card").count() >= 1
                assert page.locator(".desk-card[open]").count() == 1
            for kind, title, citation, expected in (
                ("youtube-music-payout", "YouTube", "url", "ค่าสมาชิก"),
                ("sqlite-release-date", "SQLite", "statementUrl", "ไม่ใช่ผลตรวจสอบโค้ดจากแหล่งอิสระ"),
            ):
                checked_case = next((src["originalCheck"] for evt in events for src in evt.get("sources", [])
                    if src.get("originalCheck", {}).get("kind") == kind
                    and src["originalCheck"].get("status") == "source-compared"
                    and src["originalCheck"].get(citation)), None)
                if checked_case:
                    card = page.locator(".desk-card").filter(has_text=title).first
                    assert card.locator(".original-check").get_by_text(expected, exact=False).count() == 1
                    assert checked_case[citation] in card.locator(".original-check a").evaluate_all(
                        "(links) => links.map(a => a.href)")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            if require_history:
                link = page.locator(".desk-card[open] a[href*='case=']")
                link.wait_for(timeout=12000)
                href = link.get_attribute("href")
                assert href and href.endswith("#evidence-history")
                page.goto(urljoin(base, href), wait_until="domcontentloaded")
                history = page.locator("#history-cards > details[open]")
                history.locator(".event-dossier").wait_for(timeout=12000)
                assert history.locator(".event-dossier a").count() >= 1
                assert page.locator("#evidence-history").get_attribute("open") is not None
            page.locator("#text").fill("Meta")
            page.locator("#form").evaluate("(form) => form.requestSubmit()")
            page.locator("#snapshot-results").wait_for(timeout=15000)
            checked = next((s["originalCheck"] for e in events for s in e.get("sources", [])
                            if s.get("originalCheck", {}).get("status") == "source-compared"
                            and s["originalCheck"].get("kind") == "meta-au-account-counts"), None)
            if checked:
                actual_check = page.locator("#snapshot-results .original-check").filter(
                    has_text=f'{checked["counts"]["total"]:,}')
                assert actual_check.count()
                assert actual_check.get_by_role("link").first.get_attribute("href") == checked["url"]
            elif require_original:
                raise AssertionError("No automatically verified primary record")
            if multi is not None:
                page.goto(base, wait_until="domcontentloaded")
                page.locator('[data-tier="all"]').click()
                card = page.locator("#event-" + multi["id"])
                card.locator("details.evidence > summary").click()
                panel = card.locator(".event-dossier")
                assert panel.is_visible()
                assert panel.locator(".dossier-records > li").count() == len(multi["evidence"]["records"])
                assert panel.locator('a[href*="www.usgs.gov"]').count() >= 1
                for record in multi["evidence"]["records"]:
                    assert record["url"] in panel.locator("a").evaluate_all("(links) => links.map(a => a.href)")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert not errors, errors
            page.close()
            print(f"EVIDENCE PASS {width}px: sourced case, comparison search, cross-report={multi is not None}")
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--require-original", action="store_true")
    parser.add_argument("--require-history", action="store_true")
    parser.add_argument("--site", default="site")
    args = parser.parse_args()
    if args.base:
        run(args.base.rstrip("/") + "/", args.require_original, args.require_history)
    else:
        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *_args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=args.site))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(f"http://127.0.0.1:{server.server_port}/", args.require_original, args.require_history)
        finally:
            server.shutdown()
            server.server_close()
