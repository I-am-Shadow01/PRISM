"""Software-only check of the research-study harness across all four sequences.

Uses a synthetic fixture packet. This is not human participant data and cannot
produce study evidence.
"""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

from prism import ROOT, DATA

BASE = "http://127.0.0.1:8771"
PACKET = DATA / "fixture-packet.json"


def health():
    return json.loads(urllib.request.urlopen(BASE + "/api/health", timeout=3).read())


def main():
    with subprocess.Popen([sys.executable, "serve.py", "--port", "8771"], cwd=ROOT,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
        try:
            for _ in range(50):
                if server.poll() is not None:
                    raise RuntimeError("Server exited: " + str(server.returncode))
                try:
                    health()
                    break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("Server not ready")
            checks = {}
            with sync_playwright() as p:
                browser = p.chromium.launch(channel="chrome", headless=True)
                for sequence in (1, 2, 3, 4):
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    errors = []
                    page.on("pageerror", lambda err: errors.append(str(err)))
                    page.goto(BASE + "/research-study.html")
                    page.locator("#consent").check()
                    page.locator("#sequence").select_option(str(sequence))
                    page.locator("#packet").set_input_files(str(PACKET))
                    page.locator("#setup button").click()
                    for round_number in (1, 2):
                        page.get_by_role("button", name="อ่านเสร็จแล้ว").click()
                        for select in page.locator("form select").all():
                            select.select_option(index=1)
                        page.locator("form button").click()
                        if round_number == 1:
                            page.get_by_role("button", name="เริ่มรอบถัดไป").click()
                    expect(page.locator("#study h2")).to_have_text("จบการทดลอง")
                    assert page.get_by_role("button", name="ส่งออกผลแบบไม่ระบุชื่อ").count() == 0
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    assert not errors, errors
                    checks["sequence" + str(sequence)] = {"rounds": 2, "passed": True, "pageErrors": errors}
                    page.close()
                browser.close()
            result = {"fixture": True, "sequences": checks,
                      "note": "Synthetic software check only; not human participant data"}
            print(json.dumps(result))
        finally:
            server.terminate()


if __name__ == "__main__":
    main()
