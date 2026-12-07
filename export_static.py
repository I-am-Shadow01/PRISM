"""Write a static copy of the release-cleared demo that any host can serve.

GitHub Pages cannot run Python, so this export runs the same code the live
server runs (`serve.current_data` then `prism.brief`) and writes the exact JSON
each budget would return. The browser does no ranking of its own, so what a
judge opens is the real engine output, not a mock.

The export is a dated snapshot. `export_static.py --check` fails when a snapshot
is old enough that the brief would be empty, which is the one way a static demo
can silently break.

    python prism.py ingest --demo
    python prism.py build --demo
    python export_static.py --out site
"""
from pathlib import Path
import argparse
import copy
import datetime as dt
import json
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import prism  # noqa: E402
import serve  # noqa: E402
from source_evidence import public_snapshot_valid  # noqa: E402

BUDGETS = (3, 5, 10, 15)
BANGKOK = dt.timezone(dt.timedelta(hours=7))


def bangkok_text(stamp):
    if not stamp:
        return "ไม่ทราบเวลา"
    try:
        moment = dt.datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return "ไม่ทราบเวลา"
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=dt.timezone.utc)
    return moment.astimezone(BANGKOK).strftime("%d/%m/%Y %H:%M")


def build_payload(source, minutes):
    """Mirror serve.Handler.do_GET exactly, on a private copy."""
    data = serve.current_data(copy.deepcopy(source))
    events = data["events"]
    if minutes is None:
        data.update(total=len(events), selectedMinutes=5, events=events)
        return data
    data.update(total=len(events), selectedMinutes=minutes, events=events,
                brief=prism.brief(events, minutes))
    return data


def health_payload(data):
    events = data["events"]
    fresh = sum(1 for e in events if e.get("fresh"))
    ok = sum(1 for s in data["sourceStatus"] if s.get("ok"))
    return {
        "status": "ready" if fresh else "degraded" if events else "empty",
        "updated": data["updated"],
        "eventCount": len(events),
        "freshCount": fresh,
        "sources": len(data["sourceStatus"]),
        "sourcesOk": ok,
        "sourceSuccessRate": round(ok / len(data["sourceStatus"]), 3) if data["sourceStatus"] else None,
    }


def reset_dir(path):
    """Remove an old export even when Windows has a transient handle on it.

    OneDrive and on-access scanners briefly lock freshly written folders, which
    makes a plain rmtree fail with WinError 5 on this machine. Retry, then fall
    back to emptying what can be emptied; copytree overwrites the rest.
    """
    if not path.exists():
        return
    for wait in (0, 0.4, 1.2):
        if wait:
            time.sleep(wait)
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            return
    for child in list(path.iterdir()):
        try:
            shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink()
        except OSError:
            pass
    print(f"warning: could not fully remove {path}; overwriting in place")


def export(data_dir, web_dir, out_dir):
    source = json.loads((data_dir / "events.json").read_text(encoding="utf-8"))
    if not public_snapshot_valid(source, prism.demo_approved_ids()):
        raise ValueError("Refusing to export snapshot with sources not cleared for release")
    reset_dir(out_dir)
    shutil.copytree(web_dir, out_dir, dirs_exist_ok=True)

    api = out_dir / "api"
    api.mkdir(parents=True, exist_ok=True)

    for minutes in BUDGETS:
        payload = build_payload(source, minutes)
        (api / f"feed-{minutes}.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8")

    events_payload = build_payload(source, None)
    (api / "events.json").write_text(
        json.dumps(events_payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")
    (api / "health.json").write_text(
        json.dumps(health_payload(events_payload), ensure_ascii=False),
        encoding="utf-8")

    (out_dir / "static-config.js").write_text(
        "window.PRISM_STATIC=true;window.PRISM_SNAPSHOT=%s;\n"
        % json.dumps(bangkok_text(events_payload["updated"]), ensure_ascii=False),
        encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    return events_payload


def check(out_dir):
    problems = []
    for minutes in BUDGETS:
        payload = json.loads((out_dir / "api" / f"feed-{minutes}.json").read_text(encoding="utf-8"))
        brief = payload.get("brief") or []
        fresh = [e for e in payload["events"] if e.get("fresh")]
        print(f"  {minutes:>2} min: {len(brief)} cards from {len(fresh)} fresh events "
              f"({len(payload['events'])} total)")
        if not brief:
            problems.append(f"{minutes}-minute brief is empty; the snapshot is probably too old")
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(ROOT / "data-demo"))
    parser.add_argument("--web", default=str(ROOT / "web"))
    parser.add_argument("--out", default=str(ROOT / "site"))
    parser.add_argument("--check", action="store_true",
                        help="Only verify an existing export")
    args = parser.parse_args()
    out_dir = Path(args.out)

    if args.check:
        problems = check(out_dir)
    else:
        payload = export(Path(args.data), Path(args.web), out_dir)
        print(f"wrote {out_dir} from {payload['updated']} "
              f"({len(payload['events'])} events, {bangkok_text(payload['updated'])} ICT)")
        problems = check(out_dir)
    if problems:
        for problem in problems:
            print("FAIL", problem, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
