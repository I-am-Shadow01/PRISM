"""Blognone original news headline/link/byline only (publisher CC BY 3.0)."""
import datetime as dt
import hashlib
import re
import time
from xml.etree import ElementTree as ET

FEED = "https://www.blognone.com/atom.xml"
ARTICLE = re.compile(r"https://www\.blognone\.com/node/[0-9]{1,12}\Z")
CREATOR = "{http://purl.org/dc/elements/1.1/}creator"
LICENCE = "https://creativecommons.org/licenses/by/3.0/"
LIMIT = 1_000_000
TTL = dt.timedelta(hours=72)


def parse(raw, checked, source):
    from prism import parse_date

    # This publisher uses UTF-8 RSS even though its endpoint is named atom.xml.
    if len(raw) > LIMIT or b"\x00" in raw or re.search(br"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("unsupported or unsafe Blognone RSS")
    root = ET.fromstring(raw)
    if root.tag != "rss" or root.find("channel") is None:
        raise ValueError("expected Blognone RSS")
    rows = []
    seen = set()
    for item in root.findall("./channel/item")[:40]:
        url = (item.findtext("link") or "").strip()
        title = (item.findtext("title") or "").strip()
        author = (item.findtext(CREATOR) or "").strip()
        published = parse_date(item.findtext("pubDate") or "")
        if (not ARTICLE.fullmatch(url) or url in seen or not 1 <= len(title) <= 220
                or not 1 <= len(author) <= 80 or not published
                or any(ord(c) < 32 for c in title + author)):
            continue
        stamp = dt.datetime.fromisoformat(published)
        if not -dt.timedelta(minutes=10) <= checked - stamp <= TTL:
            continue
        seen.add(url)
        rows.append({
            "id": hashlib.sha256(url.encode()).hexdigest()[:20],
            "title": title, "url": url, "published": published,
            # Existing UI renders publisher in visible byline and in the licence panel.
            "publisher": "Blognone · " + author, "publisherName": "Blognone", "author": author,
            "sourceId": source["id"], "sourceType": source["type"], "freshWindowHours": 72,
            "license": "CC BY 3.0", "licenseUrl": LICENCE,
        })
    return rows


def fetch(source):
    from prism import bounded_get, now

    start = time.monotonic()
    status = {"id": source["id"], "publisher": "Blognone", "checked": now(),
              "count": 0, "releaseCleared": True, "license": "CC BY 3.0",
              "licenseUrl": LICENCE, "freshWindowHours": 72}
    rows = []
    try:
        if (source["id"] != "blognone-headlines" or source.get("url") != FEED
                or source.get("releaseCleared") is not True or source.get("licenseUrl") != LICENCE):
            raise ValueError("unexpected Blognone source configuration")
        raw, _headers = bounded_get(FEED, {"User-Agent": "PRISM Source Audit",
                                "Accept": "application/rss+xml, application/xml"},
                          timeout=8, limit=LIMIT, attempts=1)
        rows = parse(raw, dt.datetime.fromisoformat(status["checked"]), source)
        from original_claims import check
        check(rows, bounded_get)
        status.update(ok=True, count=len(rows), lastSuccess=now(),
                      lastPublished=max((r["published"] for r in rows), default=None),
                      missingDates=0, empty=not rows)
    except (OSError, ValueError, ET.ParseError) as error:
        status.update(ok=False, error=str(error)[:240])
    status["latencyMs"] = round((time.monotonic() - start) * 1000)
    return rows, status
