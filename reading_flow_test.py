"""Chrome smoke test for the reading flow, against a release-cleared snapshot."""
import argparse
import json
import os
import subprocess
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

import export_static


def run(base):
    with sync_playwright() as p:
        args = {"headless": True}
        if os.environ.get("PRISM_CHROME"):
            args["executable_path"] = os.environ["PRISM_CHROME"]
        browser = p.chromium.launch(**args)
        for width in (390, 1440):
            page = browser.new_page(viewport={"width": width, "height": 844}, reduced_motion="reduce")
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(base, wait_until="domcontentloaded")
            first = page.locator("#feed article").first
            first.wait_for(timeout=12000)
            assert page.locator('[data-min="3"]').get_attribute("aria-pressed") == "true"
            assert page.locator("#meter-budget").inner_text() == "3:00"
            initial = round(first.bounding_box()["y"])
            page.locator("#start-brief").click()
            assert first.bounding_box()["y"] <= 150, first.bounding_box()
            assert page.evaluate("document.activeElement.matches('#feed article')")
            first.locator("details.evidence > summary").click()
            assert first.locator(".ev-line").inner_text().strip()
            assert first.locator(".src-primary").get_attribute("href").startswith(("https://", "http://"))
            first.locator(".read-toggle").click()
            assert page.evaluate("document.activeElement.matches('.read-toggle')")
            assert first.locator(".read-toggle").get_attribute("aria-pressed") == "true"
            def unavailable(route):
                route.fulfill(status=503,body="Browser smoke test")
            page.route("**/api/feed-5.json*", unavailable)
            prev = first.get_attribute("id")
            with page.expect_response(lambda resp: "api/feed-5.json" in resp.url and resp.status==503):
                page.locator('[data-min="5"]').click()
            page.wait_for_function("""() => document.querySelector('#budget-summary').textContent.includes('\u0e44\u0e21\u0e48\u0e2a\u0e33\u0e40\u0e23\u0e47\u0e08')""")
            assert page.locator("#meter-budget").inner_text() == "3:00" and first.get_attribute("id")==prev
            assert page.locator('[data-min="3"]').get_attribute("aria-pressed") == "true"
            page.unroute("**/api/feed-5.json*", unavailable)
            page.locator('[data-min="5"]').click()
            page.wait_for_function("document.querySelector('#meter-budget').textContent === '5:00'")
            assert "minutes=5" in page.url
            page.goto(base+"?minutes=10", wait_until="domcontentloaded")
            first.wait_for(timeout=12000)
            assert page.locator("#meter-budget").inner_text() == "10:00"
            assert not errs, errs
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            print(f"READING_FLOW PASS {width}px initial_y={initial}: start jump, evidence, focus, failed switch, retry, deep link")
            page.close()
        browser.close()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--base")
    cli.add_argument("--snapshot-ref",default="origin/gh-pages")
    a = cli.parse_args()
    if a.base:
        run(a.base.rstrip("/")+"/")
        return
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        data=path/"data"
        data.mkdir()
        doc=subprocess.check_output(["git","show",a.snapshot_ref+":api/events.json"])
        snapshot=json.loads(doc)
        assert snapshot.get("events")
        print("SNAPSHOT",snapshot.get("updated"),len(snapshot["events"]))
        (data/"events.json").write_bytes(doc)
        web=path/"site"
        export_static.export(data,Path(__file__).resolve().parent/"web",web/"PRISM")
        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self,*args):
                pass
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(web)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            run(f"http://127.0.0.1:{server.server_port}/PRISM/")
        finally:
            server.shutdown()
            server.server_close()


if __name__=="__main__":
    main()
