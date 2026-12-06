"""Repeated live fetch checks for the release-cleared demo registry.

This measures connectivity and parser success on this machine at one time; it
is not a guarantee for other networks, future source changes or content truth.
"""
import argparse
import datetime as dt
import json
import time
from pathlib import Path

import prism


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--delay", type=float, default=1.5)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    sources = json.loads((prism.ROOT / "sources.demo.json").read_text(encoding="utf-8"))
    results = {
        s["id"]: {"id": s["id"], "publisher": s["publisher"], "runs": 0, "ok": 0, "nonEmptyRuns": 0,
                  "counts": [], "latenciesMs": [], "errors": []}
        for s in sources
    }
    started = prism.now()
    for _ in range(args.runs):
        for source in sources:
            rows, status = prism.fetch(source)
            item = results[source["id"]]
            item["runs"] += 1
            item["ok"] += int(bool(status.get("ok")))
            item["nonEmptyRuns"] += int(bool(rows))
            item["counts"].append(len(rows))
            item["latenciesMs"].append(status.get("latencyMs"))
            if status.get("error"):
                item["errors"].append(status["error"])
            time.sleep(max(0.0, args.delay))
    finished = prism.now()

    for item in results.values():
        item["successRate"] = round(item["ok"] / item["runs"], 3) if item["runs"] else None
        latencies = [x for x in item["latenciesMs"] if isinstance(x, (int, float))]
        item["meanLatencyMs"] = round(sum(latencies) / len(latencies)) if latencies else None
        item["errors"] = item["errors"][-5:]

    checks = sum(x["runs"] for x in results.values())
    ok = sum(x["ok"] for x in results.values())
    result = {
        "note": "Live repeated fetch checks from this machine; not human evidence and not a guarantee for other networks or times.",
        "started": started,
        "finished": finished,
        "summary": {"sources": len(results), "runsPerSource": args.runs, "checks": checks,
                    "ok": ok, "successRate": round(ok / checks, 3) if checks else None},
        "sources": list(results.values()),
    }
    output = Path(args.output) if args.output else (
        prism.ROOT / "docs" / "evidence" /
        ("source-health-" + dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d") + ".json"))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), **result["summary"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
