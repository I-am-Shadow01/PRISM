"""Measure first-card time under a throttled mobile profile.

Compares uncompressed responses with gzip responses for API JSON and text
assets on the same snapshot. CDP network emulation, not a physical phone or
real cellular network.
"""
import argparse
import json
import statistics
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

import prism

PORT = 8774
BASE = f"http://127.0.0.1:{PORT}"
# 400 kbps down, 400 ms RTT, close to a weak mobile connection.
THROUGHPUT = 400 * 1024 // 8


def wait_ready():
    for _ in range(80):
        try:
            urllib.request.urlopen(BASE + "/api/health", timeout=2)
            return
        except OSError:
            time.sleep(0.2)
    raise RuntimeError("Server not ready")


def run(browser, encoding, runs):
    samples = []
    for _ in range(runs):
        context = browser.new_context(viewport={"width": 390, "height": 844},
                                      extra_http_headers={"Accept-Encoding": encoding})
        page = context.new_page()
        cdp = context.new_cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {
            "offline": False, "latency": 400,
            "downloadThroughput": THROUGHPUT, "uploadThroughput": THROUGHPUT // 2,
        })
        start = time.perf_counter()
        page.goto(BASE + "/", wait_until="commit")
        page.locator(".event").first.wait_for(timeout=60000)
        samples.append(round((time.perf_counter() - start) * 1000))
        context.close()
    return {"runs": samples, "medianMs": round(statistics.median(samples))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    out = (prism.ROOT / ("data-demo" if args.demo else "data") / "evidence")
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "serve.py", "--port", str(PORT)] + (["--demo"] if args.demo else [])
    server = subprocess.Popen(command, cwd=prism.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_ready()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            identity = run(browser, "identity", args.runs)
            gzip = run(browser, "gzip", args.runs)
            browser.close()
        ratio = round(identity["medianMs"] / gzip["medianMs"], 2)
        result = {
            "note": "Chrome CDP emulation at 400 kbps and 400 ms RTT; not a physical phone. "
                    "Same snapshot, identity vs gzip for API JSON and text assets.",
            "demo": args.demo,
            "network": {"latencyMs": 400, "downloadKbps": 400},
            "identity": identity, "gzip": gzip,
            "improvementFactor": ratio,
        }
        (out / "mobile-timing.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
