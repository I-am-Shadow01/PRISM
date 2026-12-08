"""Build a bounded public audit trail from successive release-cleared snapshots."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

from official_records import BANK_NOTE, MFA, UNESCO, YOUTUBE
from original_claims import META_POST, SQLITE_NEWS_ID, SQLITE_RELEASE_FORMAT, SQLITE_VERSION
from source_evidence import QUAKE_IDS, https_host, public_snapshot_valid

MAX_ENTRIES = 96
MAX_VERSIONS = 4
MAX_INPUT_BYTES = 4_000_000
KEEP_DAYS = 30
SAVE_KEYS = ("sourceId", "publisher", "role", "url", "recordUrlExact", "articleId",
             "magnitude", "magnitudeType", "depthKm", "latitude", "longitude", "region",
             "originAgency", "observedAt", "announcedAt", "effectiveAt", "expiresAt")
CHECK_HOSTS = {"meta-au-account-counts": "about.fb.com", "sqlite-release-date": "www.sqlite.org",
               "bank-bulletin": "www.sc.com", "unesco-inscription": "ich.unesco.org",
               "youtube-music-payout": "blog.youtube"}
SCOPES = {"warning-issued", "earthquake-observation"}
ID = re.compile(r"[a-z0-9-]{8,48}")


def utc(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError("missing timezone")
    return t.astimezone(timezone.utc)


def scalar(row, keys):
    return {key: row[key] for key in keys if key in row and
            type(row[key]) in (str, int, float, bool, type(None))}


def check_view(entry):
    if not isinstance(entry, dict) or entry.get("status") != "source-compared":
        return None
    kind, url = entry.get("kind"), entry.get("url")
    if kind not in CHECK_HOSTS or https_host(url) != CHECK_HOSTS[kind]:
        return None
    result = scalar(entry, ("kind", "url", "status", "version", "asOf", "releasedOn",
                            "contextUrl", "publishedOn", "sessionNumber"))
    if kind == "youtube-music-payout":
        if url != YOUTUBE or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(result.get("publishedOn", ""))):
            return None
        return {k: result[k] for k in ("kind", "url", "status", "publishedOn")}
    if kind in ("unesco-inscription", "bank-bulletin"):
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", str(result.get("publishedOn", ""))):
            return None
        if kind == "bank-bulletin" and not BANK_NOTE.fullmatch(url):
            return None
        if kind == "unesco-inscription" and (url != UNESCO or result.get("contextUrl") != MFA
                or type(result.get("sessionNumber")) is not int or not 1 <= result["sessionNumber"] <= 100):
            return None
        return {k: result[k] for k in result if k in (
            "kind", "url", "status", "contextUrl", "publishedOn", "sessionNumber")}
    if kind == "sqlite-release-date":
        version = entry.get("version", "")
        if (not isinstance(version, str) or not SQLITE_VERSION.fullmatch(version)
                or url != SQLITE_RELEASE_FORMAT.format(version.replace(".", "_"))
                or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(result.get("releasedOn", "")))):
            return None
        statement_url = entry.get("statementUrl")
        statement_on = entry.get("statementOn")
        statement_match = SQLITE_NEWS_ID.fullmatch(statement_url) if isinstance(statement_url, str) else None
        if statement_match and statement_on == statement_match[1].replace("_", "-"):
            try:
                if datetime.fromisoformat(statement_on) >= datetime.fromisoformat(result["releasedOn"]):
                    result.update(statementUrl=statement_url, statementOn=statement_on)
            except ValueError:
                pass
    else:
        if not META_POST.fullmatch(url):
            return None
        for key, fields in [("counts", ("instagram", "facebook", "total")),
                            ("headlineCounts", ("Instagram", "Facebook"))]:
            obj = entry.get(key)
            if not isinstance(obj, dict) or not all(type(obj.get(k)) is int and 0 < obj[k] <= 10**8 for k in fields):
                return None
            result[key] = {k: obj[k] for k in fields}
        vals = result["counts"]
        if (vals["instagram"] + vals["facebook"] != vals["total"]
                or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(result.get("asOf", "")))):
            return None
    return result


def project(event, approved):
    """Keep linkable primary evidence, never full source text or personal identifiers."""
    title = event.get("title")
    if not isinstance(title, str) or not 1 <= len(title) <= 270:
        return {}
    rows = {}
    for source in event.get("sources", []):
        source_id = source.get("sourceId")
        if source_id not in approved:
            continue
        sid = source.get("id")
        url = source.get("url")
        check = check_view(source.get("originalCheck"))
        permitted_origin = isinstance(url, str) and (
            source_id == "blognone-headlines" and re.fullmatch(r"https://www\.blognone\.com/node/[0-9]{1,12}", url)
            or source_id == "wiki-th-timeline" and re.fullmatch(
                r"https://th\.wikipedia\.org/w/index\.php\?oldid=\d+#cite_ref-[A-Za-z0-9_.%-]{1,100}", url)
        )
        if check and permitted_origin and isinstance(sid, str) and re.fullmatch(r"[0-9a-f]{20}", sid):
            rows["claim-" + sid] = {"title": source.get("title", title), "sources": [{
                "id": sid, "sourceId": source["sourceId"], "title": source.get("title", title),
                "url": url, "originalCheck": check}]}
    evidence = event.get("evidence") or {}
    scope = evidence.get("scope")
    if scope not in SCOPES:
        return rows
    event_id = event.get("id")
    if not isinstance(event_id, str) or not ID.fullmatch(event_id):
        return rows
    records = []
    for item in evidence.get("records", []):
        sid = item.get("sourceId")
        if sid not in approved:
            return rows
        if scope == "earthquake-observation":
            host_ok = sid in QUAKE_IDS and https_host(item.get("url")) == QUAKE_IDS[sid][1]
        else:
            host_ok = sid == "tmd-open-warning" and https_host(item.get("url")) in {
                "data.tmd.go.th", "www.tmd.go.th", "tmd.go.th"}
        if not host_ok:
            return rows
        records.append(scalar(item, SAVE_KEYS))
    if (scope == "earthquake-observation" and len(records) < 2) or (scope == "warning-issued" and len(records) != 1):
        return rows
    records.sort(key=lambda item: (item["sourceId"], item["url"]))
    small = scalar(evidence, ("scope", "status", "ambiguousMatch"))
    if scope == "earthquake-observation":
        from source_evidence import _quake_comparison
        try:
            small["comparison"] = _quake_comparison(records)
        except (KeyError, ValueError, TypeError):
            return rows
    small.update(records=records)
    rows["event-" + event_id] = {"id": event_id, "title": title, "evidence": small, "sources": []}
    return rows


def digest(proof):
    return sha256(json.dumps(proof, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def update(snapshot, previous, approved):
    if not public_snapshot_valid(snapshot, approved):
        raise ValueError("ledger requires a release-cleared snapshot")
    stamp = utc(snapshot["updated"])
    oldest = stamp - timedelta(days=KEEP_DAYS)
    if previous and (previous.get("version") != 1 or utc(previous["updated"]) > stamp or
                     not isinstance(previous.get("entries"), dict)):
        raise ValueError("invalid or out-of-order evidence ledger")
    entries = {}
    for key, old in list(previous.get("entries", {}).items())[:MAX_ENTRIES]:
        if utc(old["lastSeen"]) < oldest:
            continue
        proof = project(old["proof"], approved).get(key)
        if proof is None:
            continue  # Approval revocation also removes historical versions.
        prior_versions = []
        for item in old.get("previous", [])[:MAX_VERSIONS]:
            prior = project(item["proof"], approved).get(key)
            if prior and utc(item["lastSeen"]) >= oldest:
                prior_versions.append({"lastSeen": item["lastSeen"], "proof": prior})
        entries[key] = {"firstSeen": old["firstSeen"], "lastSeen": old["lastSeen"],
                        "proof": proof, "previous": prior_versions}
    coverage = Counter()
    active = []
    for event in snapshot["events"]:
        proofs = project(event, approved)
        if not proofs:
            attempted = any(s.get("originalCheck") for s in event["sources"])
            coverage["unresolved" if attempted else "notCovered"] += 1
            continue
        coverage["withEvidence"] += 1
        for key, proof in proofs.items():
            active.append(key)
            previous_entry = entries.get(key)
            if previous_entry is None:
                entries[key] = {"firstSeen": snapshot["updated"], "lastSeen": snapshot["updated"],
                                "proof": proof, "previous": []}
                continue
            if digest(proof) != digest(previous_entry["proof"]):
                previous_entry["previous"] = [{"lastSeen": previous_entry["lastSeen"],
                                               "proof": previous_entry["proof"]}] + previous_entry["previous"]
                previous_entry["previous"] = previous_entry["previous"][:MAX_VERSIONS]
                previous_entry["proof"] = proof
            previous_entry["lastSeen"] = snapshot["updated"]
    ranked = sorted(entries, key=lambda k: (utc(entries[k]["lastSeen"]), k), reverse=True)[:MAX_ENTRIES]
    return {"version": 1, "updated": snapshot["updated"], "retentionDays": KEEP_DAYS,
            "coverage": {"total": len(snapshot["events"]), **{k: coverage[k] for k in
                            ("withEvidence", "unresolved", "notCovered")}},
            "active": sorted(set(active) & set(ranked)), "entries": {k: entries[k] for k in ranked}}


def read_input(path):
    p = Path(path)
    with p.open("rb") as f:
        raw = f.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("evidence input too large")
    return json.loads(raw)


def main():
    import prism
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--previous")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    previous = read_input(args.previous) if args.previous else {}
    ledger = update(read_input(args.snapshot), previous, prism.demo_approved_ids())
    text = json.dumps(ledger, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(text.encode()) > MAX_INPUT_BYTES:
        raise ValueError("ledger exceeds size budget")
    Path(args.out).write_text(text, encoding="utf-8")
    print(json.dumps(ledger["coverage"]), "ledger entries:", len(ledger["entries"]))


if __name__ == "__main__":
    main()
