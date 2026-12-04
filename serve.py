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
    def age(value):
        if not value:return float("inf")
        try:return (current-dt.datetime.fromisoformat(value)).total_seconds()
        except (TypeError,ValueError):return float("inf")
    statuses={s["id"]:s for s in data["sourceStatus"]}
    for s in statuses.values():
        s["freshness"]="unavailable" if not s.get("ok") else "stale" if age(s.get("lastPublished"))>72*3600 else "recent"
    for event in data["events"]:
        was_active=any(a.get("alert",{}).get("state")=="active" for a in event["sources"])
        for a in event["sources"]:
            alert=a.get("alert")
            if not alert:continue
            if alert.get("expires") and age(alert["expires"])>=0:
                alert["state"]="expired"
            elif alert.get("state")=="active" and (not statuses.get(a["sourceId"],{}).get("ok") or age(alert.get("checked"))>30*60):
                alert["state"]="unknown"
        active=any(a.get("alert",{}).get("state")=="active" for a in event["sources"])
        if was_active and not active:
            event["score"]=max(0,event["score"]-18)
            event["reason"]="ประกาศเตือนภัยจากหน่วยงานต้นทาง โปรดตรวจสอบเวลาหมดอายุและประกาศล่าสุด"
        ordinary=[a for a in event["sources"] if not a.get("alert")]
        event["fresh"]=active or any(-3600<=age(a["published"])<=72*3600 for a in ordinary)
    data["events"].sort(key=lambda e:(e["score"],e["published"] or ""),reverse=True)
    return data

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):
        super().__init__(*a,directory=str(Path(__file__).parent/"web"),**kw)
    def do_GET(self):
        p=urlsplit(self.path)
        if p.path in ("/api/events","/api/brief","/api/health"):
            f=DATA/"events.json"
            data=json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"events":[],"sourceStatus":[],"updated":None}
            data=current_data(data)
            events=data["events"]
            try: minutes=int(parse_qs(p.query).get("minutes",["5"])[0])
            except ValueError: minutes=5
            minutes=max(1,min(15,minutes))
            if p.path=="/api/health":
                data={"status":"ready" if events else "empty","updated":data["updated"],"eventCount":len(events),"sources":len(data["sourceStatus"])}
            else:
                data.update(total=len(events),selectedMinutes=minutes,events=brief(events,minutes) if p.path=="/api/brief" else events)
            body=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.end_headers()
            self.wfile.write(body)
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

