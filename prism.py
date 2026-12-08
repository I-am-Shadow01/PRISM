"""PRISM private metadata-only prototype. Python 3.11 standard library."""
import argparse
import concurrent.futures
import datetime as dt
import email.utils
import hashlib
import html
import json
import math
import os
import re
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from source_evidence import agency_code, attach as attach_evidence, magnitude_type, number, release_cleared, role

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("PRISM_DATA", ROOT / "data")).resolve()
UTC = dt.timezone.utc
TMD_OPEN_HOST = "data.tmd.go.th"
TMD_OPEN_PATHS = {"/api/WeatherWarningNews/v2/", "/api/DailyForecast/v2/",
                  "/api/DailySeismicEvent/v1/", "/api/WeatherForecast7DaysByRegion/v2/"}
USGS_HOST = "earthquake.usgs.gov"
USGS_PATH = "/fdsnws/event/1/query"
EMSC_HOST = "www.seismicportal.eu"
EMSC_PATH = "/fdsnws/event/1/query"
WIKI_API_HOST = "th.wikipedia.org"
WIKI_API_HOSTS = {"th.wikipedia.org", "en.wikipedia.org"}
WIKI_API_PATH = "/w/api.php"
WIKI_MONTHS = {"มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4,
               "พฤษภาคม": 5, "มิถุนายน": 6, "กรกฎาคม": 7, "สิงหาคม": 8,
               "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12}
WIKI_MONTHS_BY_NUM = {v:k for k,v in WIKI_MONTHS.items()}
EN_MONTHS = {"January":1,"February":2,"March":3,"April":4,"May":5,"June":6,
             "July":7,"August":8,"September":9,"October":10,"November":11,"December":12}
WIKI_MONTH_WORDS = {**WIKI_MONTHS, **EN_MONTHS}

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
    # Some feeds use a colon in the numeric offset, which email.utils rejects.
    s = re.sub(r"([+-]\d{2}):(\d{2})$", r"\1\2", (s or "").strip())
    for parser in (email.utils.parsedate_to_datetime, dt.datetime.fromisoformat):
        try:
            d = parser(s)
            if d.tzinfo is None:
                continue
            return d.astimezone(UTC).isoformat()
        except (ValueError, TypeError, OverflowError):
            pass
    # Thai publisher date formats use local Bangkok time and sometimes Buddhist years.
    for fmt in ("%Y-%m-%d %H:%M:%S","%Y-%m-%d %H:%M","%d/%m/%Y %H:%M:%S","%d/%m/%Y %H:%M"):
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

# Retry only transient failures. Permanent 4xx and malformed payloads fail fast.
RETRY_STATUS = {408, 425, 429, 500, 502, 503, 504}
RETRY_DELAYS = (0.5, 1.5)
HOST_MIN_INTERVAL = {"th.wikipedia.org": 1.0, "en.wikipedia.org": 1.0,
                     "data.tmd.go.th": 0.4, "earthquake.usgs.gov": 0.5,
                     "www.seismicportal.eu": 1.0}
_HOST_GATES = {}
_HOST_GATE_LOCK = threading.Lock()

def _pace(host):
    """Space request starts per host so parallel adapters do not trip rate limits."""
    interval = HOST_MIN_INTERVAL.get(host, 0.25)
    if interval <= 0:
        return
    with _HOST_GATE_LOCK:
        gate = _HOST_GATES.setdefault(host, {"lock": threading.Lock(), "last": 0.0})
    with gate["lock"]:
        wait = interval - (time.monotonic() - gate["last"])
        if wait > 0:
            time.sleep(wait)
        gate["last"] = time.monotonic()

def _open_once(request, timeout):
    return urllib.request.build_opener(NoRedirect).open(request, timeout=timeout)

def _retry_after(value):
    try:
        return max(0.0, min(5.0, float(value)))
    except (TypeError, ValueError):
        return None

def bounded_get(url, headers, timeout=15, limit=4_000_000, attempts=3):
    """Bounded, no-redirect GET with retries for transient HTTP/network errors."""
    host = urllib.parse.urlsplit(url).netloc
    error = None
    for attempt in range(attempts):
        _pace(host)
        try:
            with _open_once(urllib.request.Request(url, headers=headers), timeout) as r:
                raw = r.read(limit + 1)
            if len(raw) > limit:
                raise ValueError("Response exceeds size limit")
            return raw, r.headers
        except urllib.error.HTTPError as e:
            error = e
            if e.code not in RETRY_STATUS or attempt == attempts - 1:
                raise
            delay = _retry_after(e.headers.get("Retry-After"))
            time.sleep(delay if delay is not None else RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            error = e
            if attempt == attempts - 1:
                raise
            time.sleep(RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)])
    if error:
        raise error
    raise RuntimeError("No response")

def xml_get(url,limit=4_000_000):
    raw,_=bounded_get(url,{"User-Agent":"PRISM-private-research/0.1",
                           "Accept":"application/rss+xml, application/xml, text/xml"},
                      timeout=12,limit=limit)
    if b"\x00" in raw or re.search(br"<!\s*(DOCTYPE|ENTITY)",raw,re.I):
        raise ValueError("Unsafe or oversized XML")
    return ET.fromstring(raw)

def json_get(url,limit=4_000_000):
    """Bounded JSON read restricted to the release-cleared TMD open-data host."""
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.netloc!=TMD_OPEN_HOST or p.path not in TMD_OPEN_PATHS:
        raise ValueError("Unexpected open-data URL")
    raw,_=bounded_get(url,{"User-Agent":"PRISM-private-research/0.1",
                           "Accept":"application/json"},timeout=12,limit=limit)
    if b"\x00" in raw:
        raise ValueError("Unsafe JSON")
    return json.loads(raw.decode("utf-8-sig"))

def usgs_json_get(url,limit=4_000_000):
    """Bounded JSON read restricted to the public-domain USGS event API."""
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.netloc!=USGS_HOST or p.path!=USGS_PATH:
        raise ValueError("Unexpected USGS URL")
    raw,_=bounded_get(url,{"User-Agent":"PRISM-hackathon-research/0.1 (https://github.com/I-am-Shadow01/PRISM)",
                           "Accept":"application/geo+json, application/json"},timeout=20,limit=limit)
    if b"\x00" in raw:
        raise ValueError("Unsafe JSON")
    return json.loads(raw.decode("utf-8"))

def emsc_json_get(url,limit=4_000_000):
    """Bounded JSON read restricted to the CC BY 4.0 EMSC FDSN event API."""
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.netloc!=EMSC_HOST or p.path!=EMSC_PATH:
        raise ValueError("Unexpected EMSC URL")
    raw,_=bounded_get(url,{"User-Agent":"PRISM-hackathon-research/0.1 (https://github.com/I-am-Shadow01/PRISM)",
                           "Accept":"application/json"},timeout=20,limit=limit,attempts=4)
    if b"\x00" in raw:
        raise ValueError("Unsafe JSON")
    return json.loads(raw.decode("utf-8"))


CAP_NAMESPACE = re.compile(r"^\{urn:oasis:names:tc:emergency:cap:1\.[12]\}alert$")

def cap_key(sender, identifier, sent):
    """Stable CAP identity. An identifier alone is not globally unique."""
    sender, identifier, sent = clean(sender), clean(identifier), parse_date(sent or "")
    if not sender or not identifier or not sent:
        return None
    return (sender, identifier, sent)

def alert_key(alert):
    if not isinstance(alert, dict):
        return None
    return cap_key(alert.get("sender"), alert.get("identifier"), alert.get("sent"))

def reference_key(reference):
    """CAP references use sender,identifier,sent; reject malformed references."""
    parts = (reference or "").split(",")
    return cap_key(*parts) if len(parts) == 3 else None

def cap_alert(url,when=None):
    """Read CAP XML only under the explicit official TMD CAP path."""
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.netloc!="www.tmd.go.th" or not re.fullmatch(r"/uploads/CAP/[A-Za-z0-9_-]+\.xml",p.path) or p.query:
        return {"state":"unknown","error":"Unexpected CAP URL"}
    try:
        root=xml_get(url,1_000_000)
        if not CAP_NAMESPACE.match(root.tag):
            return {"state":"unknown","error":"Not a CAP 1.1/1.2 alert"}
        def name(x): return x.tag.rsplit("}",1)[-1]
        def field(x,k): return next((e.text for e in x if name(e)==k),None)
        info=[e for e in root if name(e)=="info"]
        thai=next((i for i in info if (field(i,"language") or "").lower().startswith("th")),info[0] if info else None)
        expires=parse_date(field(thai,"expires") or "") if thai is not None else None
        effective=parse_date(field(thai,"effective") or "") if thai is not None else None
        status=clean(field(root,"status"))
        msg=clean(field(root,"msgType"))
        sender=clean(field(root,"sender"))
        identifier=clean(field(root,"identifier"))
        sent=parse_date(field(root,"sent") or "")
        areas=[clean(field(e,"areaDesc")) for e in thai if name(e)=="area" and field(e,"areaDesc")] if thai is not None else []
        result={"state":"unknown","expires":expires,"effective":effective,"sent":sent,"status":status,"messageType":msg,"sender":sender,"severity":field(thai,"severity") if thai is not None else None,"certainty":field(thai,"certainty") if thai is not None else None,"identifier":identifier,"references":field(root,"references"),"headline":clean(field(thai,"headline")) if thai is not None else "","areas":areas,"checked":now()}
        current=when or dt.datetime.now(UTC)
        if status!="Actual" or msg not in ("Alert","Update","Cancel"):
            result["state"]="inactive"
            return result
        if not (sender and identifier and sent):
            result["error"]="Incomplete CAP identity"
            return result
        if msg=="Cancel":
            # A cancellation is valid without an optional <info> block.
            result["state"]="inactive"
            return result
        if thai is None:
            result["error"]="No CAP info"
            return result
        if not expires:
            result["error"]="Missing CAP expiry"
            return result
        if effective and dt.datetime.fromisoformat(expires)<=dt.datetime.fromisoformat(effective):
            result["error"]="CAP expiry is not after effective time"
            return result
        if dt.datetime.fromisoformat(expires)<=current:
            result["state"]="expired"
        elif effective:
            result["state"]="active" if dt.datetime.fromisoformat(effective)<=current else "scheduled"
        else:
            result["error"]="Missing CAP effective time"
        return result
    except Exception as e:
        return {"state":"unknown","error":str(e)[:200]}

def tmd_rows(value):
    if isinstance(value,list):
        return value
    if isinstance(value,dict):
        return [value] if value else []
    return []

def tmd_float(value):
    try:
        return float(str(value).strip())
    except (TypeError,ValueError):
        return None

def tmd_context_article(source,dataset,identity,title,summary,published,suffix,fresh_hours):
    """Build a non-alert TMD context item; weather context never outranks news."""
    item_id=hashlib.sha256((dataset+"|"+identity).encode()).hexdigest()[:20]
    return {"id":item_id,"title":clean(title)[:220],"summary":clean(summary)[:900],
            "url":source["url"]+"#"+suffix+"-"+item_id,"published":published,
            "freshWindowHours":fresh_hours,"publisher":source["publisher"],
            "sourceId":source["id"],"sourceType":source["type"],
            "license":source.get("license"),"licenseUrl":source.get("licenseUrl"),
            "tierCap":"B","citations":[{"url":source["url"],"title":dataset,
                                        "publisher":source["publisher"]}]}

def fetch_tmd_open(source):
    """Release-cleared TMD open-data adapter (Open Data Common, G0)."""
    start=time.monotonic()
    checked=now()
    status={"id":source["id"],"publisher":source["publisher"],"checked":checked,"count":0,"releaseCleared":True,
            "license":source.get("license"),"licenseUrl":source.get("licenseUrl")}
    articles=[]
    try:
        data=json_get(source["url"])
        dataset=source.get("dataset")
        header=((data.get("header") or data.get("Header") or {})
                if isinstance(data,dict) else {})
        if not isinstance(header,dict):
            header={}
        built=parse_date(header.get("lastBuildDate") or header.get("LastBuildDate") or "")
        if dataset=="WeatherWarningNews":
            warnings=data.get("Warnings") or {}
            rows=tmd_rows(warnings.get("Warning") if isinstance(warnings,dict) else warnings)
            for row in rows[:50]:
                title=clean(row.get("HeadlineThai") or row.get("TitleThai"))
                if not title:
                    continue
                effective=parse_date(row.get("EffectStartDate") or "")
                expires=parse_date(row.get("EffectEndDate") or "")
                announced=parse_date(row.get("AnnounceDate") or "")
                published=announced or effective or built
                web=clean(row.get("WebUrlThai") or "")
                url=canonical(web) if safe_url(web) else source["url"]
                issue=clean(row.get("IssueNo") or "")
                identity=web or "|".join((issue,title,published or ""))
                alert={"state":"unknown","status":"Actual","messageType":"Alert","sender":"TMD",
                       "identifier":issue or hashlib.sha256(identity.encode()).hexdigest()[:20],
                       "sent":published,"announcedAt":announced,"effective":effective,"expires":expires,
                       "headline":title,"areas":[],"checked":checked,
                       "provider":"data.tmd.go.th"}
                if effective and expires:
                    if expires<=checked:
                        alert["state"]="expired"
                    elif effective<=checked:
                        alert["state"]="active"
                    else:
                        alert["state"]="scheduled"
                else:
                    alert["error"]="Missing effect window"
                articles.append({"id":hashlib.sha256(identity.encode()).hexdigest()[:20],"title":title,"url":url,
                                 "published":published,"publisher":source["publisher"],"sourceId":source["id"],
                                 "sourceType":source["type"],"license":source.get("license"),
                                 "licenseUrl":source.get("licenseUrl"),"alert":alert})
        elif dataset=="DailyForecast":
            doc=data.get("DailyForecast") or {}
            title=clean("พยากรณ์อากาศ"+(doc.get("Date") or "ประจำวัน"))
            published=built
            identity=source["url"]+"|"+(published or "")
            articles.append({"id":hashlib.sha256(identity.encode()).hexdigest()[:20],"title":title,"url":source["url"],
                             "published":published,"publisher":source["publisher"],"sourceId":source["id"],
                             "sourceType":source["type"],"license":source.get("license"),
                             "licenseUrl":source.get("licenseUrl")})
        elif dataset=="DailySeismicEvent":
            if isinstance(data,list):
                rows=tmd_rows(data)
            else:
                root=data.get("DailyEarthquakes") or {}
                rows=tmd_rows(root.get("DailyEarthquake") if isinstance(root,dict) else root)
            min_magnitude=float(source.get("minMagnitude") or 0)
            min_lat=float(source.get("minLatitude",-90)); max_lat=float(source.get("maxLatitude",90))
            min_lon=float(source.get("minLongitude",-180)); max_lon=float(source.get("maxLongitude",180))
            cutoff=None
            if source.get("days"):
                cutoff=dt.datetime.fromisoformat(checked)-dt.timedelta(days=int(source["days"]))
            for row in rows[:5000]:
                if not isinstance(row,dict):
                    continue
                try:
                    magnitude=float(row.get("Magnitude"))
                    latitude=float(row.get("Latitude")); longitude=float(row.get("Longitude"))
                except (TypeError,ValueError):
                    continue
                if magnitude<min_magnitude:
                    continue
                if not (min_lat<=latitude<=max_lat and min_lon<=longitude<=max_lon):
                    continue
                stamp=clean(row.get("DateTimeUTC") or "")
                try:
                    event_time=dt.datetime.fromisoformat(stamp)
                    published=(event_time.astimezone(UTC) if event_time.tzinfo
                               else event_time.replace(tzinfo=UTC)).isoformat()
                except (TypeError,ValueError):
                    published=parse_date(stamp)
                if not published:
                    continue
                if cutoff and dt.datetime.fromisoformat(published)<cutoff:
                    continue
                origin=clean(row.get("OriginThai") or row.get("TitleThai") or "ไม่ทราบตำแหน่ง")
                depth=clean(row.get("Depth") or "")
                local=clean(row.get("DateTimeThai") or "")
                magnitude_text=f"{magnitude:g}"
                identity=f"tmd-seismic|{published}|{latitude}|{longitude}|{magnitude_text}|{origin}"
                item_id=hashlib.sha256(identity.encode()).hexdigest()[:20]
                title=f"แผ่นดินไหวขนาด {magnitude_text} {origin}"
                summary=(f"ศูนย์กลาง {origin} • ขนาด {magnitude_text} • ลึก {depth or 'ไม่ทราบ'} กม. "
                         f"• เวลาไทย {local or published}")
                articles.append({"id":item_id,"title":title[:220],"summary":summary,
                                 "url":source["url"]+"#quake-"+item_id,"published":published,
                                 "freshWindowHours":72,"publisher":source["publisher"],
                                 "sourceId":source["id"],"sourceType":source["type"],
                                 "license":source.get("license"),"licenseUrl":source.get("licenseUrl"),
                                 "magnitude":magnitude,"depthKm":float(depth) if re.fullmatch(r"\d+(?:\.\d+)?",depth) else None,
                                 "origin":origin,"latitude":latitude,"longitude":longitude,
                                 "magnitudeType":magnitude_type(row.get("MagnitudeType")),
                                 "originAgency":agency_code(row.get("Agency")),"tierCap":"B"})
            status["freshWindowHours"]=72
        elif dataset=="WeatherForecast7DaysByRegion":
            overall=data.get("OverallForecast") or {}
            regions=tmd_rows(overall.get("RegionForecast") if isinstance(overall,dict) else overall)
            for row in regions[:20]:
                if not isinstance(row,dict):
                    continue
                name=clean(row.get("RegionNameThai") or row.get("RegionNameEnglish"))
                description=clean(row.get("DescriptionThai") or row.get("DescriptionEnglish"))
                if not name or not description or not built:
                    continue
                # Identity follows the forecast text, not the dataset rebuild time: TMD
                # refreshes LastBuildDate on every request, so a build-time key would
                # re-emit an unchanged forecast as a new item on every ingest.
                articles.append(tmd_context_article(source,dataset,f"{name}|{description}",
                    f"พยากรณ์อากาศ 7 วัน {name}",description,built,"forecast-region",72))
            status["freshWindowHours"]=72
        else:
            raise ValueError("Unknown TMD open-data dataset")
        status.update(ok=True,count=len(articles),lastSuccess=now(),
                      lastPublished=max((a["published"] for a in articles if a["published"]),default=None),
                      missingDates=sum(not a["published"] for a in articles))
        if not articles:
            status["empty"]=True
    except Exception as e:
        status.update(ok=False,error=str(e)[:300])
    status["latencyMs"]=round((time.monotonic()-start)*1000)
    return articles,status

def wiki_json_get(url):
    """Bounded MediaWiki parse request for an allowed Wikipedia language host."""
    p=urllib.parse.urlsplit(url)
    q=urllib.parse.parse_qs(p.query)
    if p.scheme!="https" or p.netloc not in WIKI_API_HOSTS or p.path!=WIKI_API_PATH:
        raise ValueError("Unexpected Wikipedia API URL")
    if q.get("action")!=["parse"] or q.get("format")!=["json"]:
        raise ValueError("Unexpected Wikipedia API action")
    raw,_=bounded_get(url,{"User-Agent":"PRISM-hackathon-research/0.1 (https://github.com/I-am-Shadow01/PRISM)",
                           "Accept":"application/json"},timeout=20,limit=3_000_000)
    if b"\x00" in raw:
        raise ValueError("Unsafe Wikipedia response")
    return json.loads(raw.decode("utf-8"))

WIKI_DATE_PREFIX = re.compile(
    r"^\s*(\d{1,2})\s*(?:[–—-]\s*(\d{1,2})\s*)?(" + "|".join(WIKI_MONTH_WORDS) + r")\s*[–—:-]?\s*")
WIKI_REF_ID = re.compile(r'<li id="cite(?:&#95;|_)note-([^"]+)"[^>]*>(.*?)</li>', re.S)
WIKI_REF_LINK = re.compile(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.S)

def wiki_section(text,month):
    """Return the HTML between the month heading and the next heading."""
    m=re.search(r'<h[23][^>]*\bid="'+re.escape(month)+r'"',text)
    if not m:
        return None
    nxt=re.search(r'<h[23][\s>]',text[m.end():])
    return text[m.start():m.end()+nxt.start() if nxt else len(text)]

def wiki_references(text):
    refs={}
    for key,body in WIKI_REF_ID.findall(text):
        links=[]
        for url,label in WIKI_REF_LINK.findall(body):
            url=clean(url)
            if not safe_url(url) or "wikipedia.org" in url or "wikimedia.org" in url:
                continue
            label=clean(re.sub(r"<[^>]+>"," ",label))
            item={"url":canonical(url),"title":label[:160] or urllib.parse.urlsplit(url).hostname,
                  "publisher":(urllib.parse.urlsplit(url).hostname or "").removeprefix("www.")}
            if all(x["url"]!=item["url"] for x in links):
                links.append(item)
        if links:
            refs[key]=links
    return refs

def wiki_headline(text):
    """Lead clause for grouping and cards; the full summary stays in the evidence."""
    for sep in ("：", ":"):
        i=text.find(sep)
        if 8<=i<=140:
            return text[:i].strip()
    first=re.split(r"(?<=[.!?])\s+",text,1)[0]
    if len(first)>140:
        first=first[:140].rsplit(" ",1)[0].rstrip(" ,;")
    return first.strip().rstrip(".!?")

def fetch_wikipedia(source):
    """Release-cleared Thai Wikipedia timeline adapter (CC BY-SA 4.0).

    The community-written summary is reused with attribution; each item keeps
    links to the original sources it cites so readers can inspect provenance.
    """
    start=time.monotonic()
    checked=now()
    status={"id":source["id"],"publisher":source["publisher"],"checked":checked,"count":0,
            "releaseCleared":True,"license":source.get("license"),"licenseUrl":source.get("licenseUrl")}
    articles=[]
    try:
        page=source.get("page")
        if not page:
            raise ValueError("Missing Wikipedia page")
        params={"action":"parse","page":page,"prop":"text|revid","format":"json",
                "formatversion":"2","disableeditsection":"1"}
        api_host=source.get("apiHost") or WIKI_API_HOST
        if api_host not in WIKI_API_HOSTS:
            raise ValueError("Unapproved Wikipedia host")
        url=f"https://{api_host}{WIKI_API_PATH}?"+urllib.parse.urlencode(params)
        data=wiki_json_get(url)
        parsed=data.get("parse") or {}
        text=parsed.get("text") or ""
        revid=parsed.get("revid")
        if not text or not revid:
            raise ValueError("Wikipedia page has no parsed content")
        year_match=re.search(r"พ\.ศ\.\s*(\d{4})",page)
        year=source.get("year") or (int(year_match.group(1))-543 if year_match else dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).year)
        month=source.get("month") or WIKI_MONTHS_BY_NUM[dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).month]
        if month not in WIKI_MONTH_WORDS:
            raise ValueError("Unknown month")
        section=wiki_section(text,month)
        if not section:
            raise ValueError("Month section not found")
        refs=wiki_references(text)
        permalink=f"https://{api_host}/w/index.php?oldid={revid}"
        last_day=1
        seen=set()
        for index,raw in enumerate(re.findall(r'<li[^>]*>(.*?)</li>',section,flags=re.S)):
            body=re.sub(r"<sup[^>]*>.*?</sup>"," ",raw,flags=re.S)
            body=re.sub(r"<style[^>]*>.*?</style>"," ",body,flags=re.S)
            plain=clean(re.sub(r"<[^>]+>"," ",body))
            plain=clean(re.sub(r"\[\s*\d+\s*\]"," ",plain))
            match=WIKI_DATE_PREFIX.match(plain)
            if match:
                last_day=int(match.group(1))
                month_num=WIKI_MONTH_WORDS[match.group(3)]
                title=plain[match.end():].strip(" –—-:")
            else:
                month_num=WIKI_MONTH_WORDS[month]
                title=plain.strip(" –—-:")
            if len(title)<20:
                continue
            summary=title[:800]
            headline=wiki_headline(title)
            title=headline[:220].rstrip()+"…" if len(headline)>220 else headline
            if len(title)<12:
                continue
            day=last_day
            try:
                published=dt.datetime(year,month_num,day,12,0,tzinfo=dt.timezone(dt.timedelta(hours=7))).isoformat()
            except ValueError:
                continue
            keys=re.findall(r'href="#cite(?:&#95;|_)note-([^"]+)"',raw)
            # A revision permalink is shared by every item; the cite_ref anchor
            # makes each row a distinct URL that scrolls to its own claim.
            anchor=f"#cite_ref-{keys[0]}" if keys else f"#item-{index}"
            item_url=permalink+anchor
            identity=f"{page}|{revid}|{index}|{summary}"
            if summary in seen:
                continue
            seen.add(summary)
            citations=[]
            for key in keys:
                for citation in refs.get(key,[]):
                    if all(c["url"]!=citation["url"] for c in citations):
                        citations.append(citation)
                if len(citations)>=3:
                    break
            articles.append({"id":hashlib.sha256(identity.encode()).hexdigest()[:20],"title":title,
                             "summary":summary,"url":item_url,"published":published,"datePrecision":"day",
                             "freshWindowHours":168,
                             "publisher":source["publisher"],"sourceId":source["id"],
                             "sourceType":source["type"],"license":source.get("license"),
                             "licenseUrl":source.get("licenseUrl"),"revision":revid,
                             "citations":citations})
        if not articles:
            raise ValueError("No usable timeline items")
        status.update(ok=True,count=len(articles),lastSuccess=now(),
                      lastPublished=max((a["published"] for a in articles),default=None),
                      missingDates=0,freshWindowHours=168,page=page,revision=revid,month=month)
        if not any(a["citations"] for a in articles):
            status["citationsMissing"]=True
    except Exception as e:
        status.update(ok=False,error=str(e)[:300])
    status["latencyMs"]=round((time.monotonic()-start)*1000)
    return articles,status

def fetch_usgs(source):
    """Public-domain USGS earthquake feed, restricted to a configured region."""
    start=time.monotonic()
    checked=now()
    status={"id":source["id"],"publisher":source["publisher"],"checked":checked,"count":0,
            "releaseCleared":True,"license":source.get("license"),"licenseUrl":source.get("licenseUrl")}
    articles=[]
    try:
        base=source.get("url")
        p=urllib.parse.urlsplit(base or "")
        if p.scheme!="https" or p.netloc!=USGS_HOST or p.path!=USGS_PATH:
            raise ValueError("Unexpected USGS endpoint")
        days=int(source.get("days",7))
        current=dt.datetime.fromisoformat(checked)
        params={"format":"geojson",
                "starttime":(current-dt.timedelta(days=days)).strftime("%Y-%m-%d"),
                "endtime":(current+dt.timedelta(days=1)).strftime("%Y-%m-%d"),
                "minlatitude":source.get("minLatitude",5),"maxlatitude":source.get("maxLatitude",21),
                "minlongitude":source.get("minLongitude",96),"maxlongitude":source.get("maxLongitude",106),
                "minmagnitude":source.get("minMagnitude",4.0),"orderby":"time"}
        data=usgs_json_get(base+"?"+urllib.parse.urlencode(params))
        features=data.get("features") or []
        for feature in features[:100]:
            if not isinstance(feature,dict):
                continue
            props=feature.get("properties") or {}
            geometry=feature.get("geometry") or {}
            coords=geometry.get("coordinates") or []
            event_id=clean(feature.get("id") or "")
            event_url=clean(props.get("url") or "")
            if not event_id or not safe_url(event_url):
                continue
            try:
                magnitude=float(props.get("mag"))
                published=dt.datetime.fromtimestamp(float(props.get("time"))/1000,UTC).isoformat()
            except (TypeError,ValueError,OverflowError,OSError):
                continue
            place=clean(props.get("place") or "ไม่ทราบตำแหน่ง")
            depth=coords[2] if len(coords)>2 else None
            try:
                depth_text=f"{float(depth):g}"
            except (TypeError,ValueError):
                depth_text="ไม่ทราบ"
            magnitude_text=f"{magnitude:g}"
            title=f"แผ่นดินไหวขนาด {magnitude_text} {place}"
            if len(title)>220:
                title=title[:220].rstrip()+"…"
            summary=f"USGS • M{magnitude_text} • {place} • ลึก {depth_text} กม. • {published}"
            if props.get("tsunami")==1:
                summary+=" • ธงสึนามิ: 1"
            articles.append({"id":hashlib.sha256(("usgs|"+event_id).encode()).hexdigest()[:20],
                             "title":title,"summary":summary,"url":event_url,"published":published,
                             "freshWindowHours":72,"publisher":source["publisher"],
                             "sourceId":source["id"],"sourceType":source["type"],
                             "license":source.get("license"),"licenseUrl":source.get("licenseUrl"),
                             "magnitude":magnitude,"origin":place,"depthKm":number(depth,-20,800),
                             "latitude":number(coords[1],-90,90) if len(coords)>1 else None,
                             "longitude":number(coords[0],-180,180) if coords else None,
                             "magnitudeType":magnitude_type(props.get("magType")),
                             "originAgency":agency_code(props.get("net")),
                             "citations":[{"url":event_url,"title":place[:160] or event_id,
                                           "publisher":"USGS"}],"tierCap":"B"})
        if not articles and features:
            raise ValueError("No usable USGS events")
        status.update(ok=True,count=len(articles),lastSuccess=now(),
                      lastPublished=max((a["published"] for a in articles),default=None),
                      missingDates=0,freshWindowHours=72)
        if not articles:
            status["empty"]=True
    except Exception as e:
        status.update(ok=False,error=str(e)[:300])
    status["latencyMs"]=round((time.monotonic()-start)*1000)
    return articles,status

def fetch_emsc(source):
    """CC BY 4.0 EMSC earthquake feed, restricted to a configured region."""
    start=time.monotonic()
    checked=now()
    status={"id":source["id"],"publisher":source["publisher"],"checked":checked,"count":0,
            "releaseCleared":True,"license":source.get("license"),"licenseUrl":source.get("licenseUrl")}
    articles=[]
    try:
        base=source.get("url")
        p=urllib.parse.urlsplit(base or "")
        if p.scheme!="https" or p.netloc!=EMSC_HOST or p.path!=EMSC_PATH:
            raise ValueError("Unexpected EMSC endpoint")
        days=int(source.get("days",7))
        current=dt.datetime.fromisoformat(checked)
        params={"format":"json",
                "starttime":(current-dt.timedelta(days=days)).strftime("%Y-%m-%d"),
                "endtime":(current+dt.timedelta(days=1)).strftime("%Y-%m-%d"),
                "minlatitude":source.get("minLatitude",5),"maxlatitude":source.get("maxLatitude",21),
                "minlongitude":source.get("minLongitude",96),"maxlongitude":source.get("maxLongitude",106),
                "minmagnitude":source.get("minMagnitude",2.5),"limit":100}
        data=emsc_json_get(base+"?"+urllib.parse.urlencode(params))
        features=data.get("features") or []
        for feature in features[:100]:
            if not isinstance(feature,dict):
                continue
            props=feature.get("properties") or {}
            geometry=feature.get("geometry") or {}
            coords=geometry.get("coordinates") or []
            unid=clean(props.get("unid") or feature.get("id") or "")
            if not unid:
                continue
            event_url=("https://www.seismicportal.eu/eventdetails.html?unid="
                       +urllib.parse.quote(unid,safe=""))
            if not safe_url(event_url):
                continue
            try:
                magnitude=float(props.get("mag"))
                published=parse_date(props.get("time") or "")
            except (TypeError,ValueError):
                continue
            if not published:
                continue
            region=clean(props.get("flynn_region") or "ไม่ทราบตำแหน่ง")
            depth=tmd_float(props.get("depth"))
            depth_text=f"{depth:g}" if depth is not None else "ไม่ทราบ"
            magnitude_text=f"{magnitude:g}"
            title=f"แผ่นดินไหวขนาด {magnitude_text} {region}"
            summary=(f"EMSC • M{magnitude_text} • {region} • ลึก {depth_text} กม. • {published}")
            articles.append({"id":hashlib.sha256(("emsc|"+unid).encode()).hexdigest()[:20],
                             "title":title[:220],"summary":summary,"url":event_url,
                             "published":published,"freshWindowHours":72,
                             "publisher":source["publisher"],"sourceId":source["id"],
                             "sourceType":source["type"],"license":source.get("license"),
                             "licenseUrl":source.get("licenseUrl"),"magnitude":magnitude,
                             "origin":region,"depthKm":depth,
                             "latitude":number(coords[1],-90,90) if len(coords)>1 else None,
                             "longitude":number(coords[0],-180,180) if coords else None,
                             "magnitudeType":magnitude_type(props.get("magtype")),
                             "originAgency":agency_code(props.get("auth")),
                             "citations":[{"url":event_url,"title":region[:160] or unid,
                                           "publisher":"EMSC-CSEM"}],"tierCap":"B"})
        if not articles and features:
            raise ValueError("No usable EMSC events")
        status.update(ok=True,count=len(articles),lastSuccess=now(),
                      lastPublished=max((a["published"] for a in articles),default=None),
                      missingDates=0,freshWindowHours=72)
        if not articles:
            status["empty"]=True
    except Exception as e:
        status.update(ok=False,error=str(e)[:300])
    status["latencyMs"]=round((time.monotonic()-start)*1000)
    return articles,status

def fetch(source):
    if source.get("method")=="TMD-OPEN-DATA":
        return fetch_tmd_open(source)
    if source.get("method")=="WIKIPEDIA-TIMELINE":
        return fetch_wikipedia(source)
    if source.get("method")=="USGS-EARTHQUAKE":
        return fetch_usgs(source)
    if source.get("method")=="EMSC-EARTHQUAKE":
        return fetch_emsc(source)
    if source.get("method")=="GFZ-EARTHQUAKE":
        import sys
        from gfz_source import fetch as fetch_gfz
        return fetch_gfz(source, sys.modules[__name__])
    if source.get("method")=="BLOGNONE-RSS":
        from blognone_source import fetch as fetch_blognone
        return fetch_blognone(source)
    start = time.monotonic()
    status = {"id":source["id"], "publisher":source["publisher"],"checked":now(),"count":0,"releaseCleared":bool(source.get("releaseCleared"))}
    articles = []
    try:
        # Only operator-configured endpoints; never fetch user-provided article URLs.
        root=xml_get(source["url"])
        cap_start=time.monotonic()
        for item in root.findall("./channel/item")[:100]:
            title = clean(item.findtext("title"))
            url = clean(item.findtext("link"))
            if not title or not safe_url(url):
                continue
            url = canonical(url)
            a={"id":hashlib.sha256(url.encode()).hexdigest()[:20],"title":title,"url":url,"published":parse_date(item.findtext("pubDate") or ""), "publisher":source["publisher"],"sourceId":source["id"],"sourceType":source["type"]}
            if source["id"]=="tmd-cap":
                # Bound the serial CAP child requests within one fetch.
                if time.monotonic()-cap_start>25:
                    break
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
    # Unique temporary file per writer, flushed before the atomic replace.
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(obj, out, ensure_ascii=False, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        # Windows can briefly deny a concurrent replace of the same target.
        for attempt in range(20):
            try:
                os.replace(temp, path)
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.01)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def source_path():
    return Path(os.environ.get("PRISM_SOURCES", ROOT/"sources.json")).resolve()

def demo_approved_ids():
    sources = json.loads((ROOT/"sources.demo.json").read_text(encoding="utf-8"))
    return {s["id"] for s in sources if release_cleared(s)}

def ingest(release_only=False):
    sources = json.loads(source_path().read_text(encoding="utf-8"))
    sources = [s for s in sources if not s.get("disabled") and
               (not release_only or release_cleared(s))]
    if release_only and not sources:
        raise ValueError("No release-cleared sources configured")
    old = load()
    prior = {s["id"]:s for s in old["sourceStatus"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(fetch,sources))
    enabled_ids = {s["id"] for s in sources}
    # Discard disabled/private rows before the merge; an uncleared cached title
    # must not make its way into the revisions of a cleared row with the same URL.
    articles = {a["url"]:a for a in old["articles"]
                if not release_only or a.get("sourceId") in enabled_ids}
    statuses = []
    for rows,s in results:
        s["evidenceRole"] = role({"sourceId": s["id"]})
        if not s["ok"]:
            s["lastSuccess"] = prior.get(s["id"],{}).get("lastSuccess")
            s["lastPublished"] = prior.get(s["id"],{}).get("lastPublished")
        s["attempts"]=prior.get(s["id"],{}).get("attempts",0)+1
        s["failures"]=prior.get(s["id"],{}).get("failures",0)+int(not s["ok"])
        s["successRate"]=round((s["attempts"]-s["failures"])/s["attempts"],3) if s["attempts"] else None
        statuses.append(s)
        from official_records import check as check_official_records
        check_official_records(rows, bounded_get)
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
        observed=bool(a.get("lastSeen")) and a["lastSeen"]>=s["checked"]
        if not s["ok"] or not observed:
            a.pop("originalCheck", None)
        if a.get("alert"):
            alert=a["alert"]
            terminal=alert.get("messageType")=="Cancel" and alert.get("state")=="inactive"
            if (not s["ok"] or not observed) and not terminal:
                alert["state"]="unknown"
            if alert.get("expires") and dt.datetime.fromisoformat(alert["expires"])<=dt.datetime.now(UTC):
                alert["state"]="expired"
        # Ordinary items older than the working window leave even if a feed repeats them.
        if not a.get("alert") and a["published"] and dt.datetime.fromisoformat(a["published"])<cutoff:
            continue
        if not a.get("alert") and not a["published"] and not observed:
            continue
        retained.append(a)
    # Bound ordinary items per source; official alerts are retained for lifecycle.
    by_source={}
    for a in retained:
        by_source.setdefault(a["sourceId"],[]).append(a)
    bounded=[]
    for sid,items in by_source.items():
        alerts=[a for a in items if a.get("alert")]
        ordinary=[a for a in items if not a.get("alert")]
        ordinary.sort(key=lambda a:(a.get("published") or "",a.get("lastSeen") or ""),reverse=True)
        bounded.extend(alerts+ordinary[:200])
    retained=bounded
    # CAP references identify notices superseded by an update or cancellation.
    # Match sender, identifier and sent time so one sender cannot cancel another.
    superseded=set()
    for a in retained:
        alert=a.get("alert",{})
        if alert.get("status")=="Actual" and alert.get("messageType") in ("Update","Cancel"):
            for ref in (alert.get("references") or "").split():
                key=reference_key(ref)
                if key:superseded.add(key)
    for a in retained:
        alert=a.get("alert",{})
        if alert_key(alert) in superseded and alert.get("state") not in ("expired","inactive"):
            alert["state"]="inactive"
    result={"updated":now(),"articles":retained,"sourceStatus":statuses}
    ok_sources=sum(1 for s in statuses if s.get("ok"))
    result["sourceSummary"]={"total":len(statuses),"ok":ok_sources,"failed":len(statuses)-ok_sources,
                             "successRate":round(ok_sources/len(statuses),3) if statuses else None,
                             "empty":sum(1 for s in statuses if s.get("empty"))}
    # Report how many records remain in the working set, not only how many were fetched.
    retained_counts=Counter(a["sourceId"] for a in retained)
    for s in statuses:
        s["fetchedCount"]=s.get("count",0)
        s["count"]=retained_counts.get(s["id"],0)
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

TIER_ORDER={"A":0,"B":1,"C":2}

def capped_tier(tier,rows,is_active=False):
    """Let a source declare a maximum tier; active official alerts are never capped."""
    if is_active:
        return tier
    caps={r.get("tierCap") for r in rows if r.get("tierCap") in TIER_ORDER}
    if not caps:
        return tier
    cap=min(caps,key=TIER_ORDER.get)
    return cap if TIER_ORDER[cap]>TIER_ORDER.get(tier,0) else tier

def cluster(articles,threshold=.72):
    from source_evidence import CONTEXT_IDS, QUAKE_IDS, quake_observation, same_quake
    observations = {a["id"]: quake_observation(a) for a in articles}
    def exact_kind(a, b):
        if a.get("sourceId") in QUAKE_IDS or b.get("sourceId") in QUAKE_IDS:
            return same_quake(observations[a["id"]], observations[b["id"]])
        if a.get("sourceId") in CONTEXT_IDS or b.get("sourceId") in CONTEXT_IDS:
            return a["id"] == b["id"]
        return None
    groups=[]
    for a in sorted(articles,key=lambda a:(a["published"] or "",a["id"]),reverse=True):
        vector=grams(a["title"])
        matches=[]
        for i,g in enumerate(groups):
            # Complete linkage avoids transitive chaining of unrelated stories.
            if any(a["published"] and b["published"] and abs((dt.datetime.fromisoformat(a["published"])-dt.datetime.fromisoformat(b["published"])).total_seconds())>172800 for b in g["rows"]):
                continue
            sim=min(cosine(vector,v) for v in g["vectors"])
            exact = [exact_kind(a,b) for b in g["rows"]]
            if all(v is True for v in exact) or (all(v is None for v in exact) and sim >= threshold):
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
    return sorted(attach_evidence(events),key=lambda e:(e["score"],e["published"] or ""),reverse=True)

def brief(events,minutes):
    # Exact 0/1 knapsack over estimated seconds. Cost includes cards, not article reading.
    budget=minutes*60
    dp=[(0,[]) for _ in range(budget+1)]
    for e in events:
        if e["tier"]=="C" or not e.get("fresh",True): continue
        cost=max(1,int(e.get("costSeconds") or e.get("minutes",1)*60))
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
    p.add_argument("--demo",action="store_true",help="Use the release-cleared demo registry and data-demo directory")
    a=p.parse_args()
    if a.demo:
        DATA=ROOT/"data-demo"
        # The semantic engine imports prism as a module while this CLI is
        # __main__; both copies must read the same release-only directory.
        os.environ["PRISM_DATA"]=str(DATA)
        os.environ["PRISM_SOURCES"]=str(ROOT/"sources.demo.json")
    snapshot=ingest(release_only=a.demo) if a.command=="ingest" else load()
    if a.demo:
        approved = demo_approved_ids()
        snapshot["articles"] = [row for row in snapshot["articles"] if row.get("sourceId") in approved]
        snapshot["sourceStatus"] = [row for row in snapshot["sourceStatus"] if row.get("id") in approved]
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
