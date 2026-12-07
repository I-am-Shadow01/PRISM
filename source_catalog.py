"""Search the Thai source register and run optional, once-per-host audits.

This is an operator tool, not part of the public feed. The register cannot
activate a connector. An HTTP success never changes clearance or evidence role.
"""
import argparse
import datetime as dt
import json
import time
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

from source_probe import parse_date, resolve

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "sources.thai-catalog.json"
MAX_BYTES = 1_000_000
ROLES = {"discovery", "primary", "observation", "fact-check", "context"}
STATES = {"existing-demo", "private-probe", "permission-hold", "auth-required",
          "link-only", "archive", "do-not-ingest", "unavailable"}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def safe_parts(url):
    p = urlsplit(url)
    if (p.scheme != "https" or not p.hostname or "." not in p.hostname or
            p.username or p.password or p.fragment or p.port not in (None, 443)):
        raise ValueError("expected a fixed public HTTPS URL")
    return p

def load_catalog(path=CATALOG):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = set()
    for row in rows:
        if row["id"] in ids or row["role"] not in ROLES or row["state"] not in STATES:
            raise ValueError("duplicate id or unknown role/state: " + row["id"])
        ids.add(row["id"])
        safe_parts(row["officialUrl"])
        if "termsUrl" in row:
            safe_parts(row["termsUrl"])
        if "probe" in row:
            p = row["probe"]
            if row["state"] in {"do-not-ingest", "auth-required"} or p["kind"] not in {"rss", "json"}:
                raise ValueError("unsupported or deliberately blocked probe")
            safe_parts(p["url"])
    return rows

def fetch_once(url):
    safe_parts(url)
    req = Request(url, headers={"User-Agent": "PRISM-Source-Catalog/1.0 (manual audit)",
                                "Accept": "application/json, application/rss+xml, application/xml, text/xml"})
    with build_opener(NoRedirect()).open(req, timeout=7) as res:
        data = res.read(MAX_BYTES + 1)
        return res.status, data, res.headers.get_content_type()

def inspect_response(spec, raw, mime):
    if len(raw) > MAX_BYTES:
        raise ValueError("payload limit exceeded")
    if mime in {"text/html", "application/xhtml+xml"}:
        raise ValueError("HTML is not a feed")
    if spec["kind"] == "json":
        body = json.loads(raw.decode("utf-8-sig"))
        records = resolve(body, spec["path"]) if spec.get("path") else body
        if not isinstance(records, (list, dict)):
            raise ValueError("unexpected JSON shape")
        return {"records": len(records) if isinstance(records, list) else None,
                "shape": "array" if isinstance(records, list) else "object"}
    if b"\x00" in raw or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("unsafe or unsupported XML encoding")
    root = ElementTree.fromstring(raw)
    tag = lambda node: node.tag.rsplit("}", 1)[-1]
    if tag(root).lower() not in {"rss", "rdf", "feed"}:
        raise ValueError("not an RSS/Atom document")
    nodes = [node for node in root.iter() if tag(node) in {"item", "entry"}]
    dated = [parse_date(n.text) for node in nodes for n in node
             if tag(n) in {"pubDate", "published", "updated", "date"}]
    newest = max((d for d in dated if d is not None), default=None)
    return {"records": len(nodes), "newestRecord": newest.isoformat() if newest else None}

def audit(rows, fetch=fetch_once, sleep=time.sleep):
    out = []
    seen_hosts = set()
    for row in rows:
        if "probe" not in row:
            continue
        spec = row["probe"]
        host = safe_parts(spec["url"]).hostname
        item = {"id": row["id"], "state": row["state"], "probeUrl": spec["url"]}
        if host in seen_hosts:
            out.append(dict(item, result="host-budget-exhausted"))
            continue
        if seen_hosts:
            sleep(1)
        seen_hosts.add(host)
        try:
            code, raw, mime = fetch(spec["url"])
            item.update(http=code, contentType=mime)
            item.update(inspect_response(spec, raw, mime), result="parsed")
        except HTTPError as e:
            item.update(http=e.code, result="http-error")
        except (OSError, UnicodeError, ValueError, ElementTree.ParseError) as e:
            item.update(result="not-parsed", detail=str(e)[:140])
        out.append(item)
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--domain", help="Filter by source domain/category label, e.g. media")
    ap.add_argument("--id", action="append", help="Select an exact source ID; repeat for multiple sources")
    ap.add_argument("--state", choices=sorted(STATES))
    ap.add_argument("--probe", action="store_true", help="One bounded GET per host; no retries/redirects")
    ap.add_argument("--output", type=Path, help="Write JSON report instead of listing on stdout")
    args = ap.parse_args()
    register = load_catalog()
    selected = set(args.id or ())
    unknown = selected - {r["id"] for r in register}
    if unknown:
        ap.error("unknown source IDs: " + ", ".join(sorted(unknown)))
    rows = [r for r in register if (not args.domain or r["category"] == args.domain)
            and (not args.state or r["state"] == args.state)
            and (not selected or r["id"] in selected)]
    result = {"counts": dict(Counter(r["state"] for r in rows)), "total": len(rows)}
    if args.probe:
        result.update(checked=dt.datetime.now(dt.timezone.utc).isoformat(), audits=audit(rows))
    else:
        result["sources"] = rows
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")

if __name__ == "__main__":
    main()
