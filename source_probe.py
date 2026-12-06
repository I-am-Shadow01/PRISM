"""Verify candidate sources against the bar PRISM actually claims.

A source is only marked `usable` when all of these hold:

1. it is reachable over https in one bounded request,
2. the payload parses into at least one item,
3. the newest item is inside the candidate's freshness window,
4. a human has recorded a verified reuse licence.

The fourth condition cannot be automated, so it lives in sources.probe.json as
`licenseVerified` and is carried through rather than inferred. Everything else
is measured on each run. Nothing here publishes or redistributes source text: it
reads one response per candidate and records counts, dates and verdicts.

Usage:
    python -X utf8 source_probe.py
    python -X utf8 source_probe.py --json docs/evidence/source-probe.json
"""
import argparse
import datetime as dt
import email.utils
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UA = "PRISM-source-probe/0.1 (https://github.com/I-am-Shadow01/PRISM)"
LIMIT = 1_500_000
TIMEOUT = 20
DATE_FIELDS = ("pubDate", "published", "updated", "date", "lastBuildDate", "time")


def parse_date(value, default_tz=dt.timezone.utc):
    if not value:
        return None
    text = str(value).strip()
    text = re.sub(r"([+-]\d{2}):(\d{2})$", r"\1\2", text)
    for parser in (email.utils.parsedate_to_datetime, dt.datetime.fromisoformat):
        try:
            parsed = parser(text)
        except (TypeError, ValueError):
            continue
        if parsed is not None:
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=default_tz)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(text, fmt).replace(tzinfo=default_tz)
        except ValueError:
            continue
    return None


def walk_dates(node, out, tz, depth=0):
    """Collect any timestamp-looking values without assuming a fixed schema."""
    if depth > 6:
        return
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, (dict, list)):
                walk_dates(value, out, tz, depth + 1)
            elif key.lower() in {f.lower() for f in DATE_FIELDS}:
                parsed = parse_date(value, tz)
                if parsed:
                    out.append(parsed)
    elif isinstance(node, list):
        for value in node[:60]:
            walk_dates(value, out, tz, depth + 1)


def resolve(payload, path):
    """Follow a dotted path so each candidate can declare where its records live."""
    node = payload
    for part in path.split("."):
        if isinstance(node, dict):
            node = node.get(part)
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return None
    return node


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read(LIMIT + 1), response.headers.get("Content-Type", "")


def probe(candidate, now):
    row = {"id": candidate["id"], "publisher": candidate.get("publisher"),
           "url": candidate["url"], "kind": candidate["kind"],
           "license": candidate.get("license"),
           "licenseVerified": bool(candidate.get("licenseVerified")),
           "note": candidate.get("note", "")}
    tz = dt.timezone(dt.timedelta(hours=candidate.get("tzHours", 0)))
    started = time.monotonic()
    try:
        parts = urllib.parse.urlsplit(candidate["url"])
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("not https")
        raw, content_type = fetch(candidate["url"])
        if len(raw) > LIMIT:
            raise ValueError("response exceeds size limit")
        row["bytes"] = len(raw)
        row["contentType"] = content_type
        items = 0
        dates = []
        if candidate["kind"] == "rss":
            if re.search(br"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
                raise ValueError("XML with DTD is not parsed")
            root = ET.fromstring(raw)
            nodes = [n for n in root.iter() if n.tag.split("}")[-1] in ("item", "entry")]
            items = len(nodes)
            for node in nodes[:40]:
                for child in node:
                    tag = child.tag.split("}")[-1]
                    if tag in DATE_FIELDS:
                        parsed = parse_date(child.text, tz)
                        if parsed:
                            dates.append(parsed)
        elif candidate["kind"] == "ckan":
            payload = json.loads(raw.decode("utf-8-sig"))
            result = payload.get("result") or {}
            items = int(result.get("count") or 0) if isinstance(result, dict) else 0
            walk_dates(result, dates, tz)
        elif candidate["kind"] in ("json", "geojson"):
            payload = json.loads(raw.decode("utf-8-sig"))
            path = candidate.get("countPath")
            if path:
                found = resolve(payload, path)
                if isinstance(found, list):
                    items = len(found)
                elif isinstance(found, dict):
                    items = 1
            else:
                for key in ("features", "events", "data", "items", "result"):
                    value = payload.get(key) if isinstance(payload, dict) else None
                    if isinstance(value, list):
                        items = max(items, len(value))
            walk_dates(payload, dates, tz)
        else:  # html
            items = 1
            row["bytesNote"] = "HTML landing page, not an item feed"

        row["items"] = items
        newest = max(dates) if dates else None
        row["newestItem"] = newest.isoformat() if newest else None
        if newest:
            # Clamp clock skew: a publisher timestamp slightly ahead of us is "now", not the future.
            age = max(0.0, (now - newest).total_seconds() / 3600)
            row["ageHours"] = round(age, 1)
            row["fresh"] = age <= candidate.get("freshHours", 168)
        else:
            row["ageHours"] = None
            row["fresh"] = None

        if not row["licenseVerified"]:
            row["verdict"] = "licence-unverified"
        elif not items:
            row["verdict"] = "empty"
        elif row["fresh"] is False:
            row["verdict"] = "stale"
        elif row["fresh"] is None:
            row["verdict"] = "no-dates"
        else:
            row["verdict"] = "usable"
    except urllib.error.HTTPError as error:
        row["verdict"] = "http-error"
        row["error"] = f"HTTP {error.code}"
    except Exception as error:  # noqa: BLE001 - probe records the failure verbatim
        row["verdict"] = "error"
        row["error"] = f"{type(error).__name__}: {error}"[:200]
    row["latencyMs"] = round((time.monotonic() - started) * 1000)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="sources.probe.json")
    parser.add_argument("--json", default=None)
    parser.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args()

    candidates = json.loads((ROOT / args.candidates).read_text(encoding="utf-8"))
    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for index, candidate in enumerate(candidates):
        if index:
            time.sleep(args.delay)
        rows.append(probe(candidate, now))

    summary = {}
    for row in rows:
        summary[row["verdict"]] = summary.get(row["verdict"], 0) + 1
    report = {
        "note": ("One bounded request per candidate. 'usable' is a technical and licence gate only: "
                 "reachable, parseable, fresh, and human-verified reuse terms. It is NOT an editorial "
                 "value judgement - PRISM additionally rejects feeds that duplicate another source or "
                 "carry no actionable information. Nothing is published here."),
        "checked": now.isoformat(),
        "candidates": len(rows),
        "verdicts": summary,
        "rows": rows,
    }
    if args.json:
        path = ROOT / args.json
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("written", path)

    width = max(len(row["id"]) for row in rows)
    for row in rows:
        detail = row.get("error") or f"items={row.get('items')} newest={row.get('newestItem')}"
        print(f"{row['id']:<{width}}  {row['verdict']:<18} {detail}")
    print(json.dumps({"candidates": len(rows), "verdicts": summary}, ensure_ascii=False))
    return report


if __name__ == "__main__":
    main()
