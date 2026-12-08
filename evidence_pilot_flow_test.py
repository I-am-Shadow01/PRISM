"""Browser test uses stub tabs, not participants or competitor results."""
import argparse
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright
from score_evidence_test import CASES, METHODS

ANSWERS = {
    "meta": ("0", "https://about.fb.com/news/2026/12/one-year-update-on-metas-compliance-with-australias-social-media-ban/"),
    "sqlite": ("1", "https://www.sqlite.org/releaselog/3_54_1.html"),
    "bank": ("2", "https://www.sc.com/en/press-release/retail-online-mobile-banking-service-update/"),
    "chud": ("0", "https://ich.unesco.org/en/RL/chud-thai-knowledge-craftsmanship-and-practices-of-the-thai-national-costume-02321"),
}


def run(base):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("PRISM_CHROME") or None)
        all_orders = []
        for group in range(4):
            c = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                    has_touch=True, accept_downloads=True)
            c.route("https://**/*", lambda route: route.fulfill(body="tool stub")
                    if "/evidence-test." not in route.request.url and "/style.css" not in route.request.url
                    else route.continue_())
            page = c.new_page()
            page.goto(base + "/evidence-test.html")
            page.locator(f"#assignment-{group}").check()
            assert page.locator("input[name=assignment]:checked").input_value() == str(group)
            page.locator("#prepare").click()
            expected = []
            for i in range(4):
                ix = i ^ [0,2,3,1][group]
                case, method = CASES[ix], METHODS[ix ^ group]
                expected.append((case, method))
                with page.expect_popup() as popup:
                    page.locator("#launch").click()
                popup.value.close()
                value, proof = ANSWERS[case]
                page.locator("#choice").select_option(value=value)
                page.locator("#proof").fill(proof)
                page.locator("#answer button").click()
                page.locator("#next").click()
            with page.expect_download() as download:
                page.locator("#save").click()
            with open(download.value.path(), encoding="utf-8") as fd:
                packet = json.load(fd)
            assert packet["group"] == group, (packet, group)
            assert [(r["case"], r["method"]) for r in packet["observations"]] == expected
            assert all(r["complete"] for r in packet["observations"])
            assert "https://" not in json.dumps(packet)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            all_orders.append(expected)
            c.close()
        for i in range(4):
            assert len({order[i][0] for order in all_orders}) == len({order[i][1] for order in all_orders}) == 4
        browser.close()
    print("PILOT FLOW PASS: four balanced orders, anonymous export, no competitor/user results")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--site", default="site")
    args = parser.parse_args()
    if args.base:
        run(args.base.rstrip("/"))
    else:
        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *_):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=args.site))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            server.server_close()
