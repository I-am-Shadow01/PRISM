"""Release-cleared demo E2E: provenance, mobile task timing, feed-outage behaviour.

This script records software behaviour only. It is not human-participant evidence.
"""
import argparse
import gzip
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright, expect

import prism
import serve

prism.DATA = (prism.ROOT / "data-demo").resolve()
os.environ["PRISM_SOURCES"] = str(prism.ROOT / "sources.demo.json")
BASE = "http://127.0.0.1:8777"
UA = "PRISM-demo-test/0.1 (https://github.com/I-am-Shadow01/PRISM)"


def http_json(path):
    return json.loads(urllib.request.urlopen(BASE + path, timeout=5).read())


def resolve(url):
    """Prove at least one cited original is reachable from this machine."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return {"url": url, "status": r.status, "contentType": r.headers.get("content-type")}


def outage_snapshot():
    """A cached snapshot must remain readable when every source is down."""
    data = json.loads((prism.DATA / "events.json").read_text(encoding="utf-8"))
    for source in data["sourceStatus"]:
        source["ok"] = False
        source["checked"] = "2026-12-01T00:00:00+00:00"
        source["lastPublished"] = "2026-12-01T00:00:00+00:00"
    served = serve.current_data(data, current=None)
    return {
        "eventsStillServed": len(served["events"]),
        "freshEvents": sum(1 for e in served["events"] if e["fresh"]),
        "unavailableSources": sum(1 for s in served["sourceStatus"] if s["freshness"] == "unavailable"),
    }


def static_asset(path, encoding):
    """Static text assets must round-trip byte-for-byte and honour gzip."""
    req = urllib.request.Request(BASE + path, headers={"Accept-Encoding": encoding, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=10) as r:
        body = r.read()
        returned = r.headers.get("Content-Encoding")
    raw = gzip.decompress(body) if returned == "gzip" else body
    name = "index.html" if path == "/" else path.lstrip("/")
    return {"path": path, "encoding": returned, "wireBytes": len(body),
            "matches": raw == (prism.ROOT / "web" / name).read_bytes()}


def write_outage_snapshot():
    """Temporarily mark every source down; return the original bytes for restore."""
    path = prism.DATA / "events.json"
    original = path.read_text(encoding="utf-8")
    data = json.loads(original)
    for source in data["sourceStatus"]:
        source["ok"] = False
        source["checked"] = "2026-12-01T00:00:00+00:00"
        source["lastPublished"] = "2026-12-01T00:00:00+00:00"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return original


def choose_navigation(page, selector):
    menu = page.locator("#menu-toggle")
    if menu.is_visible() and menu.get_attribute("aria-expanded") == "false":
        menu.click()
    page.locator(selector).click()


def main():
    global BASE
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-ingest", action="store_true")
    parser.add_argument("--port", type=int, default=8777)
    args = parser.parse_args()
    BASE = f"http://127.0.0.1:{args.port}"
    out = prism.DATA / "evidence"
    out.mkdir(parents=True, exist_ok=True)
    if not args.skip_ingest:
        for command in ("ingest", "build"):
            subprocess.run([sys.executable, "prism.py", command, "--demo"], cwd=prism.ROOT, check=True,
                           stdout=subprocess.DEVNULL)
    server = subprocess.Popen([sys.executable, "serve.py", "--demo", "--port", str(args.port)],
                              cwd=prism.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            if server.poll() is not None:
                raise RuntimeError("Server exited: " + str(server.returncode))
            try:
                http_json("/api/health")
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Server not ready")

        feed = http_json("/api/feed?minutes=3")
        assert feed["total"] > 0
        assert all(s.get("releaseCleared") for s in feed["sourceStatus"]), "demo must expose only cleared sources"
        assert all(s.get("license") for s in feed["sourceStatus"]), "every demo source needs a licence label"
        approved = prism.demo_approved_ids()
        assert {s["id"] for s in feed["sourceStatus"]} == approved
        assert len(feed["sourceStatus"]) == len(approved)
        for item in feed["events"]:
            claim = item["evidence"]
            assert claim["anchorArticleId"] == item["sources"][0]["id"]
            assert item["title"] == item["sources"][0]["title"]
            if item["sources"][0]["evidenceRole"] == "discovery":
                assert claim["status"] == "unconfirmed" and not claim["records"]
        assert all(isinstance(s.get("successRate"), (int, float)) for s in feed["sourceStatus"])
        assert sum(e["costSeconds"] for e in feed["brief"]) <= 180
        assert all(e["fresh"] and e["tier"] != "C" for e in feed["brief"])
        assert not any(e["tier"] == "A" and all(s.get("tierCap") == "B" for s in e["sources"])
                       for e in feed["events"]), "context-only groups must not become tier A"
        health = http_json("/api/health")
        assert health["sources"] == len(approved)
        # Supplementary feeds such as EMSC and Blognone may fail upstream; their
        # source status must degrade honestly without becoming a core dependency.
        core = {"wiki-th-timeline", "wiki-en-thailand", "tmd-open-warning",
                "tmd-open-daily", "tmd-open-seismic", "tmd-open-forecast7-region",
                "usgs-earthquake"}
        failed = {s["id"] for s in feed["sourceStatus"]
                  if s["id"] in core and s["freshness"] == "unavailable"}
        assert not failed, f"core sources unavailable: {sorted(failed)}"
        assert health["sourcesOk"] >= len(core)
        assert isinstance(health["sourceSuccessRate"], (int, float))
        articles = [s for e in feed["events"] for s in e["sources"]]
        assert all(prism.safe_url(s["url"]) for s in articles), "all source links must be http(s)"
        cited = [c for s in articles for c in s.get("citations", [])]
        assert cited, "the release-cleared demo must expose original-source citations"
        assert all(prism.safe_url(c["url"]) for c in cited), "citation links must be http(s)"
        multi = [e for e in feed["events"] if len(e["sources"]) > 1]
        assert multi, "the demo must show at least one grouped event"
        assets = [static_asset(path, "gzip") for path in ("/", "/app.js", "/style.css")]
        assert all(a["encoding"] == "gzip" and a["matches"] for a in assets), assets
        identity_asset = static_asset("/app.js", "identity")
        assert identity_asset["encoding"] is None and identity_asset["matches"]
        citation_check = resolve(cited[0]["url"])

        timings = {}
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            start = time.perf_counter()
            page.goto(BASE + "/", wait_until="domcontentloaded")
            page.locator(".event").first.wait_for()
            timings["firstCardMs"] = round((time.perf_counter() - start) * 1000)

            start = time.perf_counter()
            choose_navigation(page, "[data-min='3']")
            expect(page.locator("[data-min='3']")).to_have_attribute("aria-pressed", "true")
            expect(page.locator(".event")).to_have_count(len(feed["brief"]), timeout=5000)
            timings["switchTo3MinMs"] = round((time.perf_counter() - start) * 1000)

            # Open the first Wikipedia-backed card and follow its provenance.
            wiki_rows = page.locator("details.evidence li:has(a[href*='wikipedia.org/']):has(.citations)")
            if not wiki_rows.count():
                choose_navigation(page, "[data-tier='all']")
            wiki_row = wiki_rows.first
            wiki_card = page.locator(".event", has=wiki_row).first
            start = time.perf_counter()
            wiki_card.locator("details.evidence summary").click()
            expect(wiki_row.locator(".citations a").first).to_be_visible(timeout=5000)
            timings["openProvenanceMs"] = round((time.perf_counter() - start) * 1000)
            licence = wiki_row.locator(".licence").inner_text()
            assert "CC BY-SA 4.0" in licence
            cite_href = wiki_row.locator(".citations a").first.get_attribute("href")
            assert cite_href.startswith("http")
            assert wiki_row.locator(".citations a").first.get_attribute("target") == "_blank"
            item = next(e for e in feed["events"] if "event-" + e["id"] == wiki_card.get_attribute("id"))
            assert item["evidence"]["noteTh"] in wiki_card.locator("details.evidence p.quiet").first.inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors, errors
            page.screenshot(path=str(out / "demo-mobile-provenance.png"), full_page=False)

            # A grouped event must expose its multiple reports, not just a count.
            choose_navigation(page, "[data-tier='all']")
            grouped = page.locator("#event-" + multi[0]["id"])
            grouped.locator("details.evidence > summary").click()
            assert grouped.locator("details.evidence ol > li").count() == len(multi[0]["sources"])
            expected_reports = len(multi[0]["sources"])

            # Slow feed: loading state must be visible, then the same cached data appears.
            slow = browser.new_page(viewport={"width": 390, "height": 844})
            slow.route("**/api/feed?*", lambda route: (time.sleep(2), route.continue_()))
            slow.goto(BASE + "/", wait_until="commit")
            expect(slow.locator("#fresh")).to_contain_text("กำลังโหลดข้อมูล")
            slow.locator(".event").first.wait_for(timeout=10000)
            slow.close()

            # Refresh failure after a successful load must not erase the feed.
            before = page.locator(".event").count()
            page.route("**/api/feed?*", lambda route: route.abort())
            page.evaluate("refresh()")
            expect(page.locator("#fresh")).to_contain_text("อัปเดตไม่สำเร็จ")
            assert page.locator(".event").count() == before
            page.unroute("**/api/feed?*")

            # Feed outage: cached cards stay readable; every source shows unavailable and its real check age.
            outage_page = browser.new_page(viewport={"width": 390, "height": 844})
            original_snapshot = write_outage_snapshot()
            outage_ui = {}
            try:
                outage_page.goto(BASE + "/")
                outage_page.locator(".event").first.wait_for(timeout=10000)
                outage_page.locator("details.source-panel > summary").click()
                rows = outage_page.locator("#sources .source-row")
                assert rows.count() == len(feed["sourceStatus"])
                for index in range(rows.count()):
                    text = rows.nth(index).inner_text()
                    assert "ไม่พร้อมใช้งาน" in text and "ตรวจล่าสุด" in text, text
                header = outage_page.locator("#fresh").inner_text()
                assert re.search(r"0/" + str(len(feed["sourceStatus"])), header)
                outage_ui = {"sourceRows": rows.count(), "header": header, "checkAgeVisible": True,
                             "cardsVisible": outage_page.locator(".event").count()}
                outage_page.screenshot(path=str(out / "demo-outage.png"), full_page=False)
            finally:
                (prism.DATA / "events.json").write_text(original_snapshot, encoding="utf-8")
                outage_page.close()
            browser.close()

        outage = outage_snapshot()
        assert outage["eventsStillServed"] > 0
        assert outage["unavailableSources"] == len(feed["sourceStatus"])
        result = {
            "note": "Automated browser and API checks on the release-cleared demo; not human evidence.",
            "feed": {"updated": feed["updated"], "events": feed["total"],
                     "brief": len(feed["brief"]), "briefCostSeconds": sum(e["costSeconds"] for e in feed["brief"]),
                     "sources": [{"id": s["id"], "count": s["count"], "license": s.get("license"),
                                  "freshness": s["freshness"], "successRate": s.get("successRate")}
                                 for s in feed["sourceStatus"]]},
            "sourceHealth": {"sources": health["sources"], "sourcesOk": health["sourcesOk"],
                             "sourceSuccessRate": health["sourceSuccessRate"]},
            "seismicInBrief": any(s["sourceId"] in {"tmd-open-seismic", "emsc-earthquake"}
                                  for e in feed["brief"] for s in e["sources"]),
            "timingsMs": timings,
            "citation": citation_check,
            "staticAssets": [{"path": a["path"], "encoding": a["encoding"], "wireBytes": a["wireBytes"]}
                             for a in assets] + [{"path": identity_asset["path"],
                                                  "encoding": identity_asset["encoding"],
                                                  "wireBytes": identity_asset["wireBytes"]}],
            "groupedEvent": {"id": multi[0]["id"], "reports": expected_reports,
                             "publishers": sorted({s["publisher"] for s in multi[0]["sources"]})},
            "outage": outage,
            "outageUi": outage_ui,
            "pageErrors": errors,
        }
        (out / "demo-test.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
