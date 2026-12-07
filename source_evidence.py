"""Conservative provenance for the exact claim selected as an event's headline.

Retrieval and topic grouping are not fact checking. Only audited adapters can
supply structured evidence. An encyclopedia citation is a lead, not proof.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from datetime import datetime
import math
import re
from urllib.parse import urlsplit

CONTEXT_IDS = {"tmd-open-daily", "tmd-open-forecast7-region"}
QUAKE_IDS = {
    "tmd-open-seismic": ("tmd", "data.tmd.go.th"),
    "usgs-earthquake": ("usgs", "earthquake.usgs.gov"),
    "emsc-earthquake": ("emsc", "www.seismicportal.eu"),
    "gfz-earthquake": ("gfz", "geofon.gfz.de"),
}
WINDOW_SECONDS = 90
WINDOW_KM = 40
MAX_CANDIDATES = 96
MAGNITUDE_TYPES = {"mb", "ml", "md", "ms", "mw", "mww", "mwr", "mwb", "mwp", "mwc"}
AGENCY_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,31}")


STATUS_NOTES_TH = {
    'unconfirmed': 'ลิงก์ที่แนบไว้ช่วยตามไปดูที่มา แต่ยังไม่ได้ยืนยันข้อกล่าวอ้างในพาดหัว',
    'primary-record': 'พบประกาศในข้อมูลของกรมอุตุฯ ยืนยันการออกประกาศ ไม่ได้ยืนยันว่าผลกระทบเกิดขึ้นแล้ว',
    'context-only': 'ข้อมูลนี้เป็นพยากรณ์ ไม่ใช่รายงานสิ่งที่เกิดขึ้นแล้ว',
    'observation': 'พบรายงานการตรวจวัดหนึ่งแหล่ง ยังไม่ยืนยันจากแหล่งอิสระ',
    'multiple-reports': 'พบ {report_count} รายงานที่น่าจะกล่าวถึงเหตุเดียวกัน แต่ยังไม่ทราบว่าตรวจวัดอย่างเป็นอิสระจากกันหรือไม่',
    'estimates-differ': 'รายงานที่น่าจะกล่าวถึงเหตุเดียวกันให้ค่าขนาดต่างกัน แม้จะใช้มาตราชนิดเดียวกัน',
}


def https_host(value):
    if not isinstance(value, str) or not value or any(c in value for c in "\r\n\t\\ "):
        return None
    try:
        url = urlsplit(value)
        if url.scheme == "https" and url.hostname == url.netloc.lower():
            return url.hostname
    except ValueError:
        pass
    return None


def release_cleared(source):
    """An available API, a name, or a truthy string is not a reuse grant."""
    license_name = source.get("license")
    return (source.get("releaseCleared") is True and not source.get("researchOnly")
            and not source.get("disabled") and isinstance(license_name, str) and bool(license_name.strip())
            and bool(https_host(source.get("licenseUrl"))))


def public_snapshot_valid(data, approved):
    """Do not export/serve a private source even if an old cache is selected."""
    if not isinstance(data, dict):
        return False
    if not isinstance(data.get("sourceStatus"), list) or not isinstance(data.get("events"), list):
        return False
    def allowed(row, key):
        return isinstance(row, dict) and isinstance(row.get(key), str) and row[key] in approved

    for status in data["sourceStatus"]:
        if not allowed(status, "id"):
            return False
    for event in data["events"]:
        if not isinstance(event, dict) or not isinstance(event.get("sources"), list) or not event["sources"]:
            return False
        if any(not allowed(row, "sourceId") for row in event["sources"]):
            return False
        provenance = event.get("evidence")
        if provenance is not None:
            if not isinstance(provenance, dict) or not isinstance(provenance.get("records"), list):
                return False
            if any(not allowed(row, "sourceId") for row in provenance["records"]):
                return False
    return True


def role(row):
    identity = row.get("sourceId")
    if identity in QUAKE_IDS:
        return "observation"
    if identity in CONTEXT_IDS:
        return "context"
    if identity == "tmd-open-warning":
        return "primary"
    return "discovery"


def timestamp(value):
    try:
        result = datetime.fromisoformat(value)
        return result.timestamp() if result.tzinfo is not None else None
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def number(value, low, high):
    if isinstance(value, bool):
        return None
    try:
        val = float(value)
        return val if math.isfinite(val) and low <= val <= high else None
    except (TypeError, ValueError, OverflowError):
        return None


def magnitude_type(value):
    kind = value.strip().lower() if isinstance(value, str) else ""
    return kind if kind in MAGNITUDE_TYPES else None


def agency_code(value):
    code = value.strip().lower() if isinstance(value, str) else ""
    return code if AGENCY_ID.fullmatch(code) else None


def _valid_date(value):
    return value if timestamp(value) is not None else None


def _warning(row):
    # An exact TMD issue establishes issuance, not that forecast effects occurred.
    alert = row.get("alert") or {}
    if not isinstance(alert, dict):
        return None
    url = row.get("url")
    host = https_host(url)
    if (alert.get("provider") != "data.tmd.go.th" or alert.get("sender") != "TMD"
            or alert.get("status") != "Actual" or alert.get("messageType") != "Alert"
            or not alert.get("identifier") or alert.get("headline") != row.get("title")
            or timestamp(alert.get("sent")) is None
            or host not in {"www.tmd.go.th", "tmd.go.th", "data.tmd.go.th"}):
        return None
    path = urlsplit(url).path
    return {
        "articleId": row["id"], "sourceId": row["sourceId"], "publisher": row.get("publisher"),
        "role": "primary", "recordId": alert["identifier"], "url": url,
        "announcedAt": _valid_date(alert.get("announcedAt", alert.get("sent"))),
        "effectiveAt": _valid_date(alert.get("effective")),
        "expiresAt": _valid_date(alert.get("expires")),
        "recordUrlExact": (host in {"www.tmd.go.th", "tmd.go.th"}
                           and bool(re.fullmatch(r"/warning-and-events/warning-storm/[^/]+/?", path))),
    }


def _observation(row):
    identity = row.get("sourceId")
    publisher_group, expected_host = QUAKE_IDS[identity]
    url = row.get("url")
    reported = timestamp(row.get("published"))
    magnitude = number(row.get("magnitude"), -2, 12)
    latitude = number(row.get("latitude"), -90, 90)
    longitude = number(row.get("longitude"), -180, 180)
    if https_host(url) != expected_host or None in (reported, magnitude, latitude, longitude):
        return None
    # Attribution, when provided, points to an upstream contributor; it does
    # not establish that two networks used separate sensors or analysis.
    kind = magnitude_type(row.get("magnitudeType"))
    return (reported, latitude, longitude, {
        "articleId": row["id"], "sourceId": identity, "publisher": row.get("publisher"),
        "role": "observation", "url": url, "magnitude": magnitude, "magnitudeType": kind,
        "depthKm": number(row.get("depthKm"), -20, 800),
        "latitude": latitude, "longitude": longitude,
        "region": row["origin"][:120] if isinstance(row.get("origin"), str) else None,
        "recordUrlExact": identity != "tmd-open-seismic",
        "originAgency": agency_code(row.get("originAgency")),
        "publisherGroup": publisher_group, "observedAt": row["published"],
    })


def _distance(a, b):
    phi_a, phi_b = math.radians(a[1]), math.radians(b[1])
    theta = math.radians(a[2] - b[2])
    h = math.sin((phi_a - phi_b) / 2) ** 2 + math.cos(phi_a) * math.cos(phi_b) * math.sin(theta / 2) ** 2
    return 12742 * math.asin(min(1, math.sqrt(max(0, h))))


def quake_observation(row):
    """Prepare a validated observation for pairing; unknowns must not merge."""
    return _observation(row) if row.get("sourceId") in QUAKE_IDS else None


def same_quake(a, b):
    return (a is not None and b is not None
            and a[3]["publisherGroup"] != b[3]["publisherGroup"]
            and abs(a[0] - b[0]) <= WINDOW_SECONDS
            and _distance(a, b) <= WINDOW_KM)


def _publisher_group(row):
    source_id = row.get("sourceId") or ""
    if source_id.startswith("wiki-"):
        return "wikipedia"
    if source_id.startswith("tmd-"):
        return "tmd"
    if source_id in QUAKE_IDS:
        return QUAKE_IDS[source_id][0]
    return str(row.get("publisherName") or row.get("publisher") or source_id).casefold()


def _shared_key(record):
    agency = record["originAgency"]
    if agency:
        return "agency:" + agency
    return "publisher:" + record["publisherGroup"]


def _status_for_quakes(anchor, observations, times):
    moment = anchor[0]
    left = bisect_left(times, moment - WINDOW_SECONDS)
    right = bisect_right(times, moment + WINDOW_SECONDS)
    own = anchor[3]
    if right - left > MAX_CANDIDATES:
        # A dense swarm is ambiguous, rather than an invitation to over-match.
        return "observation", [own], True
    by_publisher = Counter()
    matching = []
    for i in range(left, right):
        candidate = observations[i]
        if candidate is anchor or _distance(anchor, candidate) > WINDOW_KM:
            continue
        record = candidate[3]
        by_publisher[record["publisherGroup"]] += 1
        matching.append(candidate)
    if by_publisher[own["publisherGroup"]] or any(count > 1 for count in by_publisher.values()):
        return "observation", [own], True
    # Use complete linkage rather than chaining through a shared neighbour.
    for i, candidate in enumerate(matching):
        if any(abs(candidate[0] - other[0]) > WINDOW_SECONDS or _distance(candidate, other) > WINDOW_KM
               for other in matching[i + 1:]):
            return "observation", [own], True
    records = [own] + [item[3] for item in matching]
    if not matching:
        return "observation", records, False
    # Never compare mixed/unknown scales. This compares estimates, not truth.
    scale_values = {}
    for record in records:
        kind = record["magnitudeType"]
        if kind:
            scale_values.setdefault(kind, []).append(record["magnitude"])
    differs = any(max(values) - min(values) >= 0.6 - 1e-9 for values in scale_values.values())
    if differs:
        return "estimates-differ", records, False
    return "multiple-reports", records, False


def _quake_comparison(records):
    """Compare reported fields, without selecting a winning estimate."""
    groups = {}
    for r in records:
        if r["magnitudeType"] is not None:
            groups.setdefault(r["magnitudeType"], []).append(r)
    depths = [r["depthKm"] for r in records if r["depthKm"] is not None]
    return {
        "depthRangeKm": [min(depths), max(depths)] if len(depths) >= 2 else None,
        "magnitudeByScale": [
            {"scale": scale, "minimum": min(r["magnitude"] for r in group),
             "maximum": max(r["magnitude"] for r in group), "count": len(group)}
            for scale, group in sorted(groups.items()) if len(group) >= 2
        ],
        "scalesNotComparable": len(records) > 1 and (
            len(groups) != 1 or any(r["magnitudeType"] is None for r in records)
        ),
        "sharedUpstream": sorted(
            a for a, n in Counter(r["originAgency"] for r in records
                                  if r["originAgency"]).items() if n > 1
        ),
    }


def attach(events):
    """Annotate selected claims and sources without making new requests.

    A per-build time index avoids rescanning all articles for every quake. The
    local candidate window is bounded. Topic relatedness does not enter the
    evidence state or the attention ranking.
    """
    observations = []
    by_id = {}
    for event in events:
        for row in event["sources"]:
            item_role = role(row)
            row["evidenceRole"] = item_role
            if item_role == "observation":
                datum = _observation(row)
                if datum is not None:
                    observations.append(datum)
                    by_id[row["id"]] = datum
    observations.sort(key=lambda item: (item[0], item[3]["articleId"]))
    times = [item[0] for item in observations]
    for event in events:
        anchor = event["sources"][0]
        role_name = anchor["evidenceRole"]
        state, scope, records, ambiguous = "unconfirmed", "headline", [], False
        if role_name == "primary":
            record = _warning(anchor)
            if record is not None:
                state, scope, records = "primary-record", "warning-issued", [record]
        elif role_name == "context":
            state, scope = "context-only", "forecast-issued"
        elif role_name == "observation":
            datum = by_id.get(anchor["id"])
            if datum is not None:
                state, records, ambiguous = _status_for_quakes(datum, observations, times)
                scope = "earthquake-observation"
        leads = 0
        if role_name == "discovery":
            citations = anchor.get("citations")
            if isinstance(citations, list):
                leads = len({c["url"] for c in citations if isinstance(c, dict) and https_host(c.get("url"))})
        note = STATUS_NOTES_TH[state].format(report_count=len(records))
        old_note = event.get("evidence", {}).get("noteTh")
        existing = event.get("uncertainty", "")
        if old_note and existing.endswith(old_note):
            existing = existing[:-len(old_note)].strip()
        event["uncertainty"] = " ".join(item for item in (existing, note) if item)
        counted = records if scope == "earthquake-observation" else event["sources"]
        usable = [r for r in counted if https_host(r.get("url"))]
        publishers = {_publisher_group(r) for r in usable} - {""}
        unique_reports = {r["url"].split("#", 1)[0] for r in usable}
        event["evidence"] = {
            "version": 1, "noteTh": note, "anchorArticleId": anchor["id"], "status": state, "scope": scope,
            "records": records, "citationLeadCount": leads,
            "reportCount": len(unique_reports), "reportPublisherCount": len(publishers),
            "reportedOriginGroups": len({_shared_key(r) for r in records if r["role"] == "observation"}),
            "independentConfirmation": False,
        }
        if scope == "earthquake-observation":
            event["evidence"]["comparison"] = _quake_comparison(records)
        if ambiguous:
            event["evidence"]["ambiguousMatch"] = True
    return events
