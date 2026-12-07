"""Verify the exported static site in a real browser.

Two modes:

    python static_test.py                      # serves site/ locally on 8770
    python static_test.py --url https://...    # checks the deployed judge link

The live server test (browser_test.py) proves the engine; this proves the copy a
judge actually opens from a static host: relative paths, precomputed budgets,
all configured source rows and no failed requests.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
PORT = 8770


def audit(page):
    return page.evaluate("""() => {
      const issues=[];
      if(document.documentElement.lang!=='th')issues.push('document language is not Thai');
      const h1=document.querySelectorAll('h1');
      if(h1.length!==1)issues.push('expected one h1, found '+h1.length);
      const name=el=>(el.getAttribute('aria-label')||el.textContent||'').trim().length>0;
      document.querySelectorAll('button').forEach((b,i)=>{if(!name(b))issues.push('button '+i+' has no accessible name');});
      document.querySelectorAll('a').forEach((a,i)=>{if(!name(a))issues.push('link '+i+' has no accessible name');});
      document.querySelectorAll('input,select,textarea').forEach((f,i)=>{
        if(!((f.labels&&f.labels.length)||f.getAttribute('aria-label')||f.getAttribute('aria-labelledby')))
          issues.push('field '+i+' has no label');
      });
      document.querySelectorAll('img').forEach((img,i)=>{if(!img.hasAttribute('alt'))issues.push('image '+i+' has no alt');});
      return issues;
    }""")


def load_json(url):
    with urllib.request.urlopen(url, timeout=20) as response:
        return json.loads(response.read())


def snapshot_sizes(base):
    counts = {m: len(load_json(f"{base}/api/feed-{m}.json")["brief"]) for m in (3, 5, 10, 15)}
    events = load_json(f"{base}/api/events.json")
    return counts, len(events["sourceStatus"]), events["updated"]


def run(base, out_dir):
    counts, sources, updated = snapshot_sizes(base)
    checks = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        for name, viewport in [("desktop", {"width": 1440, "height": 900}),
                               ("mobile", {"width": 390, "height": 844})]:
            page = browser.new_page(viewport=viewport)
            errors, bad = [], []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("response", lambda r: bad.append((r.status, r.url))
                    if r.status >= 400 and r.url.startswith(base) else None)
            page.goto(base + "/", wait_until="networkidle")
            page.locator(".event").first.wait_for()
            a11y = audit(page)

            note = page.locator("#static-note")
            expect(note).to_be_visible()
            assert "สแนปช็อต" in note.inner_text(), note.inner_text()

            for minutes in (3, 15, 5):
                control = page.locator(f"[data-min='{minutes}']")
                menu = page.locator("#menu-toggle")
                if menu.is_visible() and menu.get_attribute("aria-expanded") == "false":
                    menu.click()
                control.click()
                expect(page.locator(".event")).to_have_count(counts[minutes], timeout=10000)

            page.locator(".event details.evidence summary").first.click()
            assert page.locator(".event details.evidence a").first.get_attribute("href").startswith("http")
            page.locator("details.source-panel summary").click()
            assert page.locator("#sources .source-row").count() == sources

            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            out_dir.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out_dir / (name + ".png")))
            page.goto(base + "/study.html", wait_until="networkidle")
            page.locator("#consent").check()
            expect(page.locator("#start")).to_be_enabled()
            assert not errors, errors
            assert not a11y, a11y
            assert not bad, bad
            checks[name] = {"viewport": viewport, "passed": True, "pageErrors": errors,
                            "accessibility": a11y, "badResponses": bad,
                            "cards": counts, "sourceRows": sources}
            page.close()
        browser.close()
    return {"url": base, "updated": updated, "checks": checks,
            "note": "Static export, real browser, no human participant data"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", help="Deployed URL to verify; omit to serve site/ locally")
    parser.add_argument("--out", default=str(SITE / "evidence"), help="Screenshot directory")
    args = parser.parse_args()

    server = None
    if args.url:
        base = args.url.rstrip("/")
    else:
        if not (SITE / "index.html").exists():
            raise SystemExit("site/ is missing; run python export_static.py --out site first")
        base = f"http://127.0.0.1:{PORT}"
        server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--directory", str(SITE)],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                urllib.request.urlopen(base + "/api/health.json", timeout=1).read()
                break
            except OSError:
                time.sleep(.2)
        else:
            server.terminate()
            raise RuntimeError("static server not ready")
    try:
        result = run(base, Path(args.out))
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "static-test.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
    finally:
        if server:
            server.terminate()


if __name__ == "__main__":
    main()
