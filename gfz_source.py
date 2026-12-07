from urllib.parse import urlencode, urlsplit
import datetime as dt
import hashlib
import math
import re
import time

HOST = "geofon.gfz.de"
PATH = "/fdsnws/event/1/query"
GROUP = "gfz"
EVENT_ID = re.compile(r"gfz[a-zA-Z0-9]{6,32}")
HEAD = "#EventID|Time|Latitude|Longitude|Depth/km|Author|Catalog|Contributor|ContributorID|MagType|Magnitude|MagAuthor|EventLocationName"


def fetch(source, api):
    started = time.monotonic()
    status = {"id": source["id"], "publisher": source["publisher"], "checked": api.now(),
              "count": 0, "freshWindowHours": 72, "releaseCleared": True}
    out = []
    try:
        url = urlsplit(source["url"])
        if (url.scheme, url.netloc, url.path, url.query, url.fragment) != ("https", HOST, PATH, "", ""):
            raise ValueError("Unexpected GEOFON URL")
        stop = dt.datetime.now(dt.timezone.utc)
        lower = stop - dt.timedelta(days=7)
        fmt = lambda t: t.strftime("%Y-%m-%dT%H:%M:%S")
        query = urlencode({"format": "text", "starttime": fmt(lower), "endtime": fmt(stop),
                           "minlatitude": 5, "maxlatitude": 21, "minlongitude": 96,
                           "maxlongitude": 106, "minmagnitude": 3, "limit": 60})
        raw, _ = api.bounded_get(source["url"] + "?" + query, {
            "User-Agent": "PRISM earthquake metadata (https://github.com/I-am-Shadow01/PRISM)",
            "Accept": "text/plain"}, timeout=9, limit=196608, attempts=1)
        rows = raw.decode("utf-8-sig").strip().splitlines()
        if rows and not rows[0].startswith(HEAD):
            raise ValueError("Unexpected GEOFON response schema")
        seen = set()
        for line in rows[1:61]:
            cells = line.split("|")
            if len(cells) < 13:
                continue
            ident, stamp, lat, lon, depth = cells[:5]
            author, contrib, kind, mag, place = cells[5], cells[7], cells[9], cells[10], cells[12]
            event_type = cells[13].strip().lower() if len(cells) >= 14 else ""
            if not EVENT_ID.fullmatch(ident) or ident in seen or contrib.strip().lower() != GROUP or event_type not in ("", "earthquake"):
                continue
            try:
                moment = dt.datetime.fromisoformat(stamp)
                moment = moment.replace(tzinfo=dt.timezone.utc) if moment.tzinfo is None else moment.astimezone(dt.timezone.utc)
                latitude, longitude, dep, magnitude = (float(v) for v in (lat, lon, depth, mag))
            except (ValueError, TypeError, OverflowError):
                continue
            if not (5 <= latitude <= 21 and 96 <= longitude <= 106 and 3 <= magnitude <= 10 and
                    math.isfinite(dep) and 0 <= dep <= 800 and lower <= moment <= stop):
                continue
            place = api.clean(place)[:95] or "Southeast Asia"
            published = moment.isoformat()
            event_url = "https://" + HOST + "/eqinfo/event.php?id=" + ident
            out.append({"id": hashlib.sha256(("gfz:" + ident).encode()).hexdigest()[:20],
                        "title": f"\u0e41\u0e1c\u0e48\u0e19\u0e14\u0e34\u0e19\u0e44\u0e2b\u0e27\u0e02\u0e19\u0e32\u0e14 {magnitude:g} {place}",
                        "url": event_url, "published": published, "publisher": source["publisher"],
                        "sourceId": source["id"], "sourceType": source["type"], "license": source["license"],
                        "licenseUrl": source["licenseUrl"], "latitude": latitude, "longitude": longitude,
                        "depthKm": dep, "origin": place, "magnitude": magnitude, "magnitudeType": api.magnitude_type(kind),
                        "originAgency": GROUP if not author.strip() or author.strip().lower() in {"gfz", "geofon"} else api.agency_code(author),
                        "tierCap": "B", "freshWindowHours": 72})
            seen.add(ident)
        status.update(ok=True, count=len(out), lastSuccess=api.now(),
                      lastPublished=max((r["published"] for r in out), default=None),
                      missingDates=0, empty=not out)
    except (ValueError, TypeError, AttributeError, KeyError, OverflowError, OSError) as error:
        status.update(ok=False, error=f"{type(error).__name__}: {error}"[:260])
        out = []
    status["latencyMs"] = round((time.monotonic() - started) * 1000)
    return out, status
