"""Local end-to-end smoke with actual ingested data. No human-study claim."""
import json, subprocess, sys, time, urllib.request, re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from prism import ROOT,DATA
BASE="http://127.0.0.1:8769"
def get(path): return json.loads(urllib.request.urlopen(BASE+path,timeout=3).read())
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
def main():
    out=DATA/"evidence"
    out.mkdir(exist_ok=True)
    with subprocess.Popen([sys.executable,"serve.py","--port","8769"],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as server:
        try:
            for _ in range(50):
                if server.poll() is not None:raise RuntimeError("Server exited: "+str(server.returncode))
                try:
                    assert get("/api/health")["eventCount"]>0
                    break
                except (OSError,AssertionError):time.sleep(.2)
            else:raise RuntimeError("Server not ready")
            all_data=get("/api/events")
            ids=[e["id"] for e in all_data["events"]]
            assert len(ids)==len(set(ids))
            for m in (3,5,10,15):
                events=get("/api/brief?minutes="+str(m))["events"]
                assert events and sum(e["costSeconds"] for e in events)<=m*60
                assert all(e["fresh"] and e["tier"]!="C" for e in events)
            checks={}
            with sync_playwright() as p:
                browser=p.chromium.launch(channel="chrome",headless=True)
                for name,viewport in [("desktop",{"width":1440,"height":900}),("mobile",{"width":390,"height":844})]:
                    page=browser.new_page(viewport=viewport)
                    errors=[]
                    page.on("pageerror",lambda err:errors.append(str(err)))
                    page.goto(BASE)
                    page.locator(".event").first.wait_for()
                    a11y=audit(page)
                    page.locator("[data-min='10']").focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("[data-min='10']")).to_have_class(re.compile("active"))
                    page.locator("[data-min='3']").click()
                    expect(page.locator('#reading-cost')).to_have_text(re.compile(r'[123] นาที'),timeout=10000)
                    page.screenshot(path=str(out/(name+".png")))
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.locator(".event details.evidence summary").first.click()
                    assert page.locator(".event details.evidence a").first.get_attribute("href").startswith("http")
                    page.locator("[data-tier='C']").click()
                    assert page.locator(".event").count()==sum(e["tier"]=="C" for e in all_data["events"])
                    page.locator("[data-tier='all']").click()
                    assert page.locator(".event").count()==len(ids)
                    page.locator("#search").fill("PRISM_NO_SUCH_ARTICLE_123")
                    assert page.locator(".event").count()==0
                    page.locator("#search").fill("")
                    page.locator("[data-tier='delta']").click()
                    before=page.locator(".event").count()
                    page.locator(".event .actions button").first.click()
                    page.locator("[data-tier='delta']").click()
                    assert page.locator(".event").count()==before-1
                    page.goto(BASE+"/study.html")
                    page.locator("#consent").check()
                    page.locator("#start").click()
                    page.locator("form select").first.wait_for()
                    for _ in range(2):
                        for select in page.locator("form select").all():select.select_option(index=1)
                        page.locator("form button").click()
                    assert "จบการทดลอง" in page.locator("#study h2").inner_text()
                    assert not errors,errors
                    assert not a11y,a11y
                    checks[name]={"viewport":viewport,"passed":True,"pageErrors":errors,"accessibility":a11y,"keyboardBudget":True}
                    page.close()
                browser.close()
            result={"health":get("/api/health"),"checks":checks,"note":"Automated browser interaction, not human participant data"}
            (out/"browser-test.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
            print(json.dumps(result))
        finally:server.terminate()
if __name__=="__main__":main()
