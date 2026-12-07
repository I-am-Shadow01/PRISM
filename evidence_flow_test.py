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


def run(base):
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
            page.locator(".reviewed-entry a").click()
            assert "1.536" in page.locator("h1").inner_text()
            assert page.locator("main a[href*='about.fb.com']").count() >= 2
            assert page.locator("main a[href*='esafety.gov.au']").count() >= 2
            assert page.locator("ol time").count() == 3
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            page.goto(urljoin(base, "compare.html"), wait_until="domcontentloaded")
            page.locator("#text").fill("Meta")
            page.locator("#form").evaluate("(form) => form.requestSubmit()")
            page.locator("#snapshot-results").wait_for(timeout=15000)
            if any(s.get("url") == "https://www.blognone.com/node/152335"
                   for e in events for s in e.get("sources", [])):
                assert page.locator("#snapshot-results .event-dossier").filter(has_text="1,536,000").count()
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
    parser.add_argument("--site", default="site")
    args = parser.parse_args()
    if args.base:
        run(args.base.rstrip("/") + "/")
    else:
        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *_args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=args.site))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
            server.server_close()
