from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import json
from urllib.parse import urlsplit,parse_qs
from prism import DATA,brief
import datetime as dt
import threading
import subprocess
import sys
import logging
from collections import Counter

def current_data(data, current=None):
    """Never serve a cached alert as active after expiry or a stale fetch."""
    current=current or dt.datetime.now(dt.timezone.utc)
    check_limit=30*60
    content_limit=72*3600
    def age(value):
        if not value:return float("inf")
        try:return (current-dt.datetime.fromisoformat(value)).total_seconds()
        except (TypeError,ValueError):return float("inf")
    statuses={s["id"]:s for s in data["sourceStatus"]}
    for s in statuses.values():
        # Connectivity, check age and content age are separate signals.
        if not s.get("ok"):
            s["freshness"]="unavailable"
        elif age(s.get("checked"))>check_limit:
            s["freshness"]="unverified"
        elif age(s.get("lastPublished"))>content_limit:
            s["freshness"]="stale"
        else:
            s["freshness"]="recent"
        s["checkAgeMinutes"]=round(age(s.get("checked"))/60) if age(s.get("checked"))!=float("inf") else None
    for event in data["events"]:
        was_active=any(a.get("alert",{}).get("state")=="active" for a in event["sources"])
        for a in event["sources"]:
            alert=a.get("alert")
            if not alert:continue
            status=statuses.get(a.get("sourceId"),{})
            verified=bool(status.get("ok")) and age(alert.get("checked"))<=check_limit
            terminal=alert.get("messageType")=="Cancel" and alert.get("state")=="inactive"
            if terminal:
                alert["state"]="inactive"
                continue
            if alert.get("expires") and age(alert["expires"])>=0:
                alert["state"]="expired"
                continue
            if alert.get("state") not in ("active","scheduled"):
                continue
            if not verified or alert.get("status")!="Actual" or alert.get("messageType") not in ("Alert","Update"):
                alert["state"]="unknown"
            elif alert.get("effective") and age(alert["effective"])>=0:
                alert["state"]="active"
            elif not alert.get("effective"):
                alert["state"]="unknown"
            # A verified scheduled notice remains scheduled until its effective time.
        active=any(a.get("alert",{}).get("state")=="active" for a in event["sources"])
        if not was_active and active:
            event["score"]=event.get("score",0)+18
            event["tier"]="A"
            event["reason"]="ประกาศเตือนภัยจากหน่วยงานต้นทางเริ่มมีผลตามเวลาที่ประกาศระบุ"
        elif was_active and not active:
            event["score"]=max(0,event.get("score",0)-18)
            event["reason"]="ประกาศเตือนภัยจากหน่วยงานต้นทาง โปรดตรวจสอบเวลาหมดอายุและประกาศล่าสุด"
        ordinary=[a for a in event["sources"] if not a.get("alert")]
        scheduled=any(a.get("alert",{}).get("state")=="scheduled" for a in event["sources"])
        # A verified upcoming warning is current information, not stale noise.
        event["fresh"]=active or scheduled or any(-3600<=age(a["published"])<=content_limit for a in ordinary)
    data["events"].sort(key=lambda e:(e["score"],e["published"] or ""),reverse=True)
    return data

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):
        super().__init__(*a,directory=str(Path(__file__).parent/"web"),**kw)
    def send_json(self,obj,status=200):
        body=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        p=urlsplit(self.path)
        if p.path in ("/api/events","/api/brief","/api/feed","/api/health"):
            try:
                f=DATA/"events.json"
                data=json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"events":[],"sourceStatus":[],"updated":None}
                data=current_data(data)
            except (OSError,ValueError,KeyError,TypeError):
                self.send_json({"error":"Event snapshot unavailable","events":[],"sourceStatus":[],"updated":None},503)
                return
            events=data["events"]
            try: minutes=int(parse_qs(p.query).get("minutes",["5"])[0])
            except ValueError: minutes=5
            minutes=max(1,min(15,minutes))
            if p.path=="/api/health":
                fresh=sum(1 for e in events if e.get("fresh"))
                status="ready" if fresh else "degraded" if events else "empty"
                data={"status":status,"updated":data["updated"],"eventCount":len(events),"freshCount":fresh,"sources":len(data["sourceStatus"])}
            elif p.path=="/api/feed":
                data.update(total=len(events),selectedMinutes=minutes,events=events,brief=brief(events,minutes))
            else:
                data.update(total=len(events),selectedMinutes=minutes,events=brief(events,minutes) if p.path=="/api/brief" else events)
            self.send_json(data)
        else:
            super().do_GET()
    def end_headers(self):
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        super().end_headers()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8769)
    p.add_argument("--refresh-minutes",type=int,default=0,help="Optional local refresh worker; minimum 15 minutes")
    args=p.parse_args()
    if args.refresh_minutes:
        if args.refresh_minutes<15:p.error("Refresh interval must be at least 15 minutes")
        def refresh_loop():
            wait=threading.Event()
            while not wait.wait(args.refresh_minutes*60):
                try:
                    subprocess.run([sys.executable,str(Path(__file__).with_name("prism.py")),"ingest"],timeout=180,check=True)
                except (subprocess.SubprocessError,OSError):
                    logging.exception("Refresh failed; previous event snapshot remains")
        threading.Thread(target=refresh_loop,daemon=True,name="prism-refresh").start()
    ThreadingHTTPServer(("127.0.0.1",args.port),Handler).serve_forever()
