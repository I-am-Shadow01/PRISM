"""PRISM private metadata-only prototype. Python 3.11 standard library."""
import argparse
import concurrent.futures
import datetime as dt
import email.utils
import hashlib
import html
import json
import math
import re
import time
import unicodedata
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
UTC = dt.timezone.utc

def now():
    return dt.datetime.now(UTC).isoformat()

def clean(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", html.unescape(s or ""))).strip()

def safe_url(s):
    try:
        p = urllib.parse.urlsplit(s)
        return p.scheme in ("http", "https") and bool(p.hostname) and not p.username and not p.password
    except ValueError:
        return False

def canonical(s):
    p = urllib.parse.urlsplit(s)
    q = urllib.parse.urlencode([(k,v) for k,v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_") and k not in {"fbclid","gclid"}])
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/") or "/", q, ""))

def parse_date(s):
    for parser in (email.utils.parsedate_to_datetime, dt.datetime.fromisoformat):
        try:
            d = parser(s)
            if d.tzinfo is None:
                return None
            return d.astimezone(UTC).isoformat()
        except (ValueError, TypeError, OverflowError):
            pass
    # Thai publisher date formats use local Bangkok time and sometimes Buddhist years.
    for fmt in ("%d/%m/%Y %H:%M:%S","%d/%m/%Y %H:%M"):
        try:
            d=dt.datetime.strptime(s,fmt)
            if d.year>=2400: d=d.replace(year=d.year-543)
            return d.replace(tzinfo=dt.timezone(dt.timedelta(hours=7))).astimezone(UTC).isoformat()
        except (ValueError,TypeError,OverflowError):
            pass
    return None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def xml_get(url,limit=4_000_000):
    opener=urllib.request.build_opener(NoRedirect)
    with opener.open(urllib.request.Request(url,headers={"User-Agent":"PRISM-private-research/0.1","Accept":"application/rss+xml, application/xml, text/xml"}),timeout=12) as r:
        raw=r.read(limit+1)
    if len(raw)>limit or b"\x00" in raw or re.search(br"<!\s*(DOCTYPE|ENTITY)",raw,re.I):
        raise ValueError("Unsafe or oversized XML")
    return ET.fromstring(raw)

def cap_alert(url,when=None):
    """Read CAP XML only under the explicit official TMD CAP path."""
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.netloc!="www.tmd.go.th" or not re.fullmatch(r"/uploads/CAP/[A-Za-z0-9_-]+\.xml",p.path) or p.query:
        return {"state":"unknown","error":"Unexpected CAP URL"}
    try:
        root=xml_get(url,1_000_000)
        def name(x): return x.tag.rsplit("}",1)[-1]
        def field(x,k): return next((e.text for e in x if name(e)==k),None)
        info=[e for e in root if name(e)=="info"]
        if not info: return {"state":"unknown","error":"No CAP info"}
        thai=next((i for i in info if (field(i,"language") or "").lower().startswith("th")),info[0])
        expires=parse_date(field(thai,"expires") or "")
        effective=parse_date(field(thai,"effective") or field(root,"sent") or "")
        status=field(root,"status")
        msg=field(root,"msgType")
        areas=[clean(field(e,"areaDesc")) for e in thai if name(e)=="area" and field(e,"areaDesc")]
        result={"state":"unknown","expires":expires,"effective":effective,"sent":parse_date(field(root,"sent") or ""),"status":status,"messageType":msg,"severity":field(thai,"severity"),"certainty":field(thai,"certainty"),"identifier":field(root,"identifier"),"references":field(root,"references"),"headline":clean(field(thai,"headline")),"areas":areas,"checked":now()}
        current=when or dt.datetime.now(UTC)
        if status!="Actual" or msg not in ("Alert","Update"):
            result["state"]="inactive"
        elif expires and dt.datetime.fromisoformat(expires)<=current:
            result["state"]="expired"
        elif expires and effective:
            result["state"]="active" if dt.datetime.fromisoformat(effective)<=current else "scheduled"
        return result
    except Exception as e:
        return {"state":"unknown","error":str(e)[:200]}

def fetch(source):
    start = time.monotonic()
    status = {"id":source["id"], "publisher":source["publisher"],"checked":now(),"count":0}
    articles = []
    try:
        # Only operator-configured endpoints; never fetch user-provided article URLs.
        root=xml_get(source["url"])
        for item in root.findall("./channel/item")[:100]:
            title = clean(item.findtext("title"))
            url = clean(item.findtext("link"))
            if not title or not safe_url(url):
                continue
            url = canonical(url)
            a={"id":hashlib.sha256(url.encode()).hexdigest()[:20],"title":title,"url":url,"published":parse_date(item.findtext("pubDate") or ""), "publisher":source["publisher"],"sourceId":source["id"],"sourceType":source["type"]}
            if source["id"]=="tmd-cap":
                a["alert"]=cap_alert(url)
                if a["alert"].get("sent"):
                    a["rssPublished"]=a["published"]
                    a["published"]=a["alert"]["sent"]
                if a["alert"].get("headline"):
                    a["rssTitle"]=a["title"]
                    a["title"]=a["alert"]["headline"]
            articles.append(a)
        if not articles:
            raise ValueError("No usable RSS items")
        status.update(ok=True,count=len(articles),lastSuccess=now(),lastPublished=max((a["published"] for a in articles if a["published"]),default=None),missingDates=sum(not a["published"] for a in articles))
    except Exception as e:
        status.update(ok=False,error=str(e)[:300])
    status["latencyMs"] = round((time.monotonic()-start)*1000)
    return articles,status

def write_json(path, obj):
    DATA.mkdir(exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2),encoding="utf-8")
    temp.replace(path)

def ingest():
    sources = json.loads((ROOT/"sources.json").read_text(encoding="utf-8"))
    old = load()
    prior = {s["id"]:s for s in old["sourceStatus"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(fetch,sources))
    articles = {a["url"]:a for a in old["articles"]}
    statuses = []
    for rows,s in results:
        if not s["ok"]:
            s["lastSuccess"] = prior.get(s["id"],{}).get("lastSuccess")
            s["lastPublished"] = prior.get(s["id"],{}).get("lastPublished")
        s["attempts"]=prior.get(s["id"],{}).get("attempts",0)+1
        s["failures"]=prior.get(s["id"],{}).get("failures",0)+int(not s["ok"])
        statuses.append(s)
        for a in rows:
            previous=articles.get(a["url"],{})
            a["firstSeen"]=previous.get("firstSeen") or now()
            a["lastSeen"]=now()
            a["revisions"]=list(previous.get("revisions",[]))
            if previous and previous["title"]!=a["title"]:
                a["revisions"].append({"title":previous["title"],"observed":previous.get("lastSeen")})
                a["revisions"]=a["revisions"][-10:]
            articles[a["url"]]=a
    # Keep a bounded seven-day working set. A successful fetch does not imply fresh content.
    cutoff=dt.datetime.now(UTC)-dt.timedelta(days=7)
    statuses_by_id={s["id"]:s for s in statuses}
    retained=[]
    for a in articles.values():
        s=statuses_by_id.get(a["sourceId"])
        if not s: continue
        a["sourceFresh"]=bool(s["ok"])
        if a.get("alert"):
            alert=a["alert"]
            if not s["ok"] or not a.get("lastSeen") or a["lastSeen"]<s["checked"]:
                alert["state"]="unknown"
            if alert.get("expires") and dt.datetime.fromisoformat(alert["expires"])<=dt.datetime.now(UTC):
                alert["state"]="expired"
        if a["published"] and dt.datetime.fromisoformat(a["published"])<cutoff and a.get("lastSeen", "")<s["checked"]:
            continue
        retained.append(a)
    # CAP references identify notices superseded by an update or cancellation.
    superseded=set()
    for a in retained:
        alert=a.get("alert",{})
        if alert.get("status")=="Actual" and alert.get("messageType") in ("Update","Cancel"):
            for ref in (alert.get("references") or "").split():
                parts=ref.split(",")
                if len(parts)==3:superseded.add(parts[1])
    for a in retained:
        alert=a.get("alert",{})
        if alert.get("identifier") in superseded and alert.get("state") not in ("expired","inactive"):
            alert["state"]="inactive"
    result={"updated":now(),"articles":retained,"sourceStatus":statuses}
    write_json(DATA/"snapshot.json",result)
    return result

def load():
    p=DATA/"snapshot.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"updated":None,"articles":[],"sourceStatus":[]}

def grams(s):
    s = re.sub(r"[^\w\u0e00-\u0e7f]", "", unicodedata.normalize("NFC",s).lower())
    return Counter(s[i:i+n] for n in (2,3,4) for i in range(len(s)-n+1))

def cosine(a,b):
    den = math.sqrt(sum(x*x for x in a.values())*sum(x*x for x in b.values()))
    return sum(v*b.get(k,0) for k,v in a.items())/den if den else 0

# Explicitly synthetic starter examples; NOT a benchmark or calibrated classifier.
PROTOTYPES = {
"A":["ประกาศเตือนภัยน้ำท่วมฉับพลันให้ประชาชนอพยพ","รัฐบาลเปลี่ยนกฎหมายสิทธิและสวัสดิการประชาชน","เปิดรับสมัครทุนการศึกษาและกำหนดวันสอบ","ธนาคารกลางปรับอัตราดอกเบี้ยกระทบค่าครองชีพ","ผลวิจัยพบความเสี่ยงสารพิษในน้ำดื่ม","ตรวจสอบทุจริตงบประมาณโครงการรัฐ","มลพิษโรงงานกระทบสุขภาพชุมชน","โรงเรียนปิดเนื่องจากฝุ่น PM2.5","ภัยออนไลน์หลอกลงทุนเตือนประชาชน","อาชญากรรมเครือข่ายกระทบความปลอดภัยประชาชน"],
"B":["นักกีฬาทีมชาติคว้าแชมป์การแข่งขัน","เปิดงานเทศกาลดนตรีและวัฒนธรรมท้องถิ่น","รายงานความเคลื่อนไหวการประชุมทั่วไป","กิจกรรมชุมชนประจำจังหวัด","ภาพยนตร์เรื่องใหม่เตรียมเข้าฉาย","สัมภาษณ์นักแสดงเกี่ยวกับผลงาน"],
"C":["ดาราเผยสถานะแฟนใหม่เลิกกันหรือยัง","ชาวเน็ตแห่เมนต์ดราม่าคู่รักคนดัง","เปิดภาพล่าสุดคนดังทำแฟนคลับฮือฮา","เมาท์ข่าวลือคนดังทะเลาะกันเรื่องส่วนตัว","เลขเด็ดใบ้หวยงวดนี้"]}
VECTORS = {k:[grams(t) for t in texts] for k,texts in PROTOTYPES.items()}

def classify(title):
    g=grams(title)
    scores={k:max(cosine(g,v) for v in vs) for k,vs in VECTORS.items()}
    ranked=sorted(scores,key=scores.get,reverse=True)
    best=ranked[0]
    margin=scores[best]-scores[ranked[1]]
    # Abstain on weak matches. Potential public impact prevents C suppression.
    if scores[best]<.12 or margin<.035 or (best=="C" and (scores["A"]>.11 or margin<.09)):
        return "B", "ข้อมูลจากพาดหัวยังไม่พอให้จัดชั้นอย่างมั่นใจ", scores
    reasons={"A":"ใกล้เคียงตัวอย่างข้อมูลที่มีประโยชน์หรือผลกระทบสาธารณะ","B":"ใกล้เคียงตัวอย่างข่าวบริบททั่วไป","C":"ใกล้เคียงตัวอย่างข่าวส่วนบุคคลหรือเนื้อหาที่มีคุณค่าสาธารณะต่ำ"}
    return best,reasons[best],scores

def cluster(articles,threshold=.72):
    groups=[]
    for a in sorted(articles,key=lambda a:(a["published"] or "",a["id"]),reverse=True):
        vector=grams(a["title"])
        matches=[]
        for i,g in enumerate(groups):
            # Complete linkage avoids transitive chaining of unrelated stories.
            if any(a["published"] and b["published"] and abs((dt.datetime.fromisoformat(a["published"])-dt.datetime.fromisoformat(b["published"])).total_seconds())>172800 for b in g["rows"]):
                continue
            sim=min(cosine(vector,v) for v in g["vectors"])
            if sim>=threshold:
                matches.append((sim,i))
        if matches:
            group=groups[max(matches)[1]]
            group["rows"].append(a)
            group["vectors"].append(vector)
        else:
            groups.append({"rows":[a],"vectors":[vector]})
    events=[]
    for g in groups:
        rows=g["rows"]
        first=rows[0]
        classifications=[classify(a["title"]) for a in rows]
        tier="A" if any(c[0]=="A" for c in classifications) else "C" if all(c[0]=="C" for c in classifications) else "B"
        reason=next(c[1] for c in classifications if c[0]==tier)
        score={"A":100,"B":45,"C":5}[tier]+round(max(c[2][tier] for c in classifications)*20,2)
        events.append({"id":first["id"],"title":first["title"],"tier":tier,"score":score,"reason":reason,"minutes":1,"sources":rows,"published":first["published"],"uncertainty":"จัดกลุ่มและจัดชั้นจากพาดหัวเท่านั้น ยังไม่ได้ตรวจข้อเท็จจริง"})
    return sorted(events,key=lambda e:(e["score"],e["published"] or ""),reverse=True)

def brief(events,minutes):
    # Exact 0/1 knapsack over estimated seconds. Cost includes cards, not article reading.
    budget=minutes*60
    dp=[(0,[]) for _ in range(budget+1)]
    for e in events:
        if e["tier"]=="C" or not e.get("fresh",True): continue
        cost=max(1,int(e.get("costSeconds",e["minutes"]*60)))
        for b in range(budget,cost-1,-1):
            score,selected=dp[b-cost]
            candidate=(score+e["score"],selected+[e])
            if candidate[0]>dp[b][0]:
                dp[b]=candidate
    return dp[budget][1]

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["ingest","build"])
    p.add_argument("--engine",choices=["semantic","lexical"],default="semantic")
    a=p.parse_args()
    snapshot=ingest() if a.command=="ingest" else load()
    start=time.perf_counter()
    if a.engine=="semantic":
        from engine import build
        events,stats=build(snapshot["articles"])
    else:
        events=cluster(snapshot["articles"])
        stats={"model":"character-ngram baseline"}
    stats["buildSeconds"]=round(time.perf_counter()-start,3)
    write_json(DATA/"events.json",{"updated":snapshot["updated"],"events":events,"sourceStatus":snapshot["sourceStatus"],"engine":stats})
    print(json.dumps({"articles":len(snapshot["articles"]),"events":len(events),"sources":snapshot["sourceStatus"],"tiers":dict(Counter(e["tier"] for e in events)),"engine":stats},ensure_ascii=True))

