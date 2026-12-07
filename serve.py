from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import gzip
import io
import json
import os
from urllib.parse import urlsplit,parse_qs
import prism
import factcheck_core
from source_evidence import public_snapshot_valid
import datetime as dt
import threading
import subprocess
import sys
import logging

def current_data(data, current=None):
    """Never serve a cached alert as active after expiry or a stale fetch."""
    current=current or dt.datetime.now(dt.timezone.utc)
    check_limit=30*60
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
        elif s.get("count")==0:
            s["freshness"]="empty"
        elif age(s.get("lastPublished"))>(s.get("freshWindowHours") or 72)*3600:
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
        event["fresh"]=active or scheduled or any(-3600<=age(a["published"])<=(a.get("freshWindowHours") or 72)*3600 for a in ordinary)
    data["events"].sort(key=lambda e:(e["score"],e["published"] or ""),reverse=True)
    return data

class Handler(SimpleHTTPRequestHandler):
    approved_source_ids = None
    GZIP_STATIC={".html",".js",".css",".svg",".json",".txt"}
    def __init__(self,*a,**kw):
        super().__init__(*a,directory=str(Path(__file__).parent/"web"),**kw)
    def send_head(self):
        """Gzip small text assets; HTML/JS/CSS are part of the mobile bottleneck."""
        path=Path(self.translate_path(self.path))
        if path.is_dir() and self.path.split("?",1)[0].endswith("/"):
            path=path/"index.html"
        if (self.command in ("GET","HEAD") and path.suffix.lower() in self.GZIP_STATIC
                and path.is_file() and not self.headers.get("Range")
                and "gzip" in self.headers.get("Accept-Encoding","").lower()):
            try: raw=path.read_bytes()
            except OSError: return super().send_head()
            body=gzip.compress(raw,6,mtime=0)
            self.send_response(200)
            self.send_header("Content-Type",self.guess_type(str(path)))
            self.send_header("Content-Encoding","gzip")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Last-Modified",self.date_time_string(path.stat().st_mtime))
            self.send_header("Vary","Accept-Encoding")
            self.send_header("Cache-Control","no-cache")
            self.end_headers()
            return None if self.command=="HEAD" else io.BytesIO(body)
        return super().send_head()
    def send_json(self,obj,status=200):
        body=json.dumps(obj,ensure_ascii=False).encode()
        headers=[("Content-Type","application/json; charset=utf-8"),
                 ("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")]
        if "gzip" in self.headers.get("Accept-Encoding","").lower():
            body=gzip.compress(body,6)
            headers+= [("Content-Encoding","gzip"),("Vary","Accept-Encoding")]
        self.send_response(status)
        for key,value in headers:self.send_header(key,value)
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        p=urlsplit(self.path)
        if p.path=="/api/status":
            self.send_json(factcheck_core.status_payload(self.factcheck_off()))
        elif p.path in ("/api/events","/api/brief","/api/feed","/api/health"):
            try:
                f=prism.DATA/"events.json"
                data=json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"events":[],"sourceStatus":[],"updated":None}
                if self.approved_source_ids is not None and not public_snapshot_valid(data, self.approved_source_ids):
                    raise ValueError("Snapshot contains sources not cleared for release")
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
                sources_ok=sum(1 for s in data["sourceStatus"] if s.get("ok"))
                data={"status":status,"updated":data["updated"],"eventCount":len(events),"freshCount":fresh,
                      "sources":len(data["sourceStatus"]),"sourcesOk":sources_ok,
                      "sourceSuccessRate":round(sources_ok/len(data["sourceStatus"]),3) if data["sourceStatus"] else None}
            elif p.path=="/api/feed":
                data.update(total=len(events),selectedMinutes=minutes,events=events,brief=prism.brief(events,minutes))
            else:
                data.update(total=len(events),selectedMinutes=minutes,events=prism.brief(events,minutes) if p.path=="/api/brief" else events)
            self.send_json(data)
        else:
            super().do_GET()
    def factcheck_off(self):
        """The --demo registry holds only release-cleared sources; the tools search news sites that are not cleared."""
        if self.approved_source_ids is not None and os.environ.get("PRISM_FACTCHECK_IN_DEMO")!="1":
            return "ปิดไว้ในโหมดเดโม เพราะเครื่องมือนี้ค้นเว็บข่าวที่ยังไม่ได้รับอนุญาตให้เผยแพร่ซ้ำ"
        return None
    def do_POST(self):
        """Fact-check and outlet comparison. They call paid APIs with the server's keys, so only a loopback Host is accepted."""
        p=urlsplit(self.path)
        if p.path not in ("/api/check","/api/compare"):
            self.send_json({"error":"Not found"},404)
            return
        if self.factcheck_off():
            self.send_json({"error":self.factcheck_off()},403)
            return
        port=self.server.server_address[1]
        status,obj=factcheck_core.handle_post(p.path,self.headers,self.rfile,(f"127.0.0.1:{port}",f"localhost:{port}"))
        self.send_json(obj,status)
    def end_headers(self):
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        super().end_headers()

def refresh_once(demo=False):
    """Ingest and rebuild; ingest alone would leave the served events stale."""
    script=str(Path(__file__).with_name("prism.py"))
    for command in ("ingest","build"):
        subprocess.run([sys.executable,script,command]+(["--demo"] if demo else []),
                       timeout=180,check=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8769)
    p.add_argument("--refresh-minutes",type=int,default=0,help="Optional local refresh worker; minimum 15 minutes")
    p.add_argument("--host",default="127.0.0.1",help="Bind address. Loopback by default; use 0.0.0.0 only behind a tunnel or on a network you control")
    p.add_argument("--demo",action="store_true",help="Serve only the release-cleared demo registry and data-demo directory")
    args=p.parse_args()
    if args.host not in ("127.0.0.1","localhost","::1"):
        logging.warning("Binding to %s: PRISM has no authentication, so anyone who can reach this port can read the feed. "
                        "Only do this behind a tunnel you control, and stop the server when the demo is over.",args.host)
    if args.demo:
        Handler.approved_source_ids = prism.demo_approved_ids()
        prism.DATA=prism.ROOT/"data-demo"
        os.environ["PRISM_SOURCES"]=str(prism.ROOT/"sources.demo.json")
    if args.refresh_minutes:
        if args.refresh_minutes<15:p.error("Refresh interval must be at least 15 minutes")
        def refresh_loop():
            wait=threading.Event()
            while not wait.wait(args.refresh_minutes*60):
                try:
                    refresh_once(args.demo)
                except (subprocess.SubprocessError,OSError):
                    logging.exception("Refresh failed; previous event snapshot remains")
        threading.Thread(target=refresh_loop,daemon=True,name="prism-refresh").start()
    ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
