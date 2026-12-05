"""Reproducible latency and ranking-proxy benchmark on the current local snapshot.

This measures software behaviour, not human relevance. Tier labels are produced by
the same classifier under test, so the ranking numbers are a consistency proxy and
must never be reported as NDCG against human judgments.
"""
import argparse
import datetime as dt
import json
import statistics
import time
import tracemalloc
from collections import Counter
from pathlib import Path

import engine
from evaluation import dcg
from prism import DATA, brief, cluster
from serve import current_data

BUDGETS = (3, 5, 10, 15)
RUNS = 3
LATENCY_SAMPLES = 100
RELEVANCE = {"A": 3, "B": 1, "C": 0}


def timed(fn, runs=RUNS):
    samples, result = [], None
    for _ in range(runs):
        start = time.perf_counter()
        result = fn()
        samples.append(time.perf_counter() - start)
    return result, samples


def percentile(values, fraction):
    ordered = sorted(values)
    if not ordered:
        return None
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
    return ordered[index]


def tier_counts(events):
    return dict(Counter(e["tier"] for e in events))


def multi_source(events):
    return sum(1 for e in events if len(e["sources"]) > 1)


def relevance(event):
    return RELEVANCE.get(event.get("tier"), 0)


def ndcg(selected, universe):
    gains = [relevance(e) for e in selected]
    ideal = sorted((relevance(e) for e in universe), reverse=True)[:len(selected)]
    denominator = dcg(ideal)
    return dcg(gains) / denominator if denominator else None


def a_coverage(selected, universe):
    important = {e["id"] for e in universe if e["tier"] == "A"}
    return (len({e["id"] for e in selected} & important) / len(important)) if important else None


def chronological(events, minutes):
    remaining = minutes * 60
    selected = []
    for event in sorted(events, key=lambda e: (e.get("published") or "", e["id"]), reverse=True):
        cost = max(1, int(event.get("costSeconds", 60)))
        if event.get("fresh", True) and event["tier"] != "C" and cost <= remaining:
            selected.append(event)
            remaining -= cost
    return selected


def greedy(events, minutes):
    remaining = minutes * 60
    selected = []
    for event in sorted(events, key=lambda e: (e["score"], e["published"] or ""), reverse=True):
        cost = max(1, int(event.get("costSeconds", 60)))
        if event.get("fresh", True) and event["tier"] != "C" and cost <= remaining:
            selected.append(event)
            remaining -= cost
    return selected


def ranking_row(name, selected, universe, minutes):
    return {"method": name, "selected": len(selected),
            "costSeconds": sum(max(1, int(e.get("costSeconds", 60))) for e in selected),
            "scoreSum": round(sum(e["score"] for e in selected), 2),
            "ndcgProxy": round(ndcg(selected, universe), 4) if selected else None,
            "aCoverageProxy": round(a_coverage(selected, universe), 4) if selected else None,
            "budgetMinutes": minutes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default=str(DATA / "snapshot.json"))
    parser.add_argument("--output", default=str(DATA / "benchmark.json"))
    parser.add_argument("--runs", type=int, default=RUNS)
    args = parser.parse_args()
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    articles = snapshot["articles"]
    if not articles:
        raise SystemExit("Snapshot has no articles")

    tracemalloc.start()
    engine.build(articles)
    semantic_peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.reset_peak()
    cluster(articles)
    lexical_peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()

    # Timings run without tracemalloc, which inflates Python allocation cost.
    semantic_result, semantic_times = timed(lambda: engine.build(articles), args.runs)
    semantic, semantic_stats = semantic_result
    lexical, lexical_times = timed(lambda: cluster(articles), args.runs)

    # In-process serving cost for the same generation.
    def serve_once():
        data = current_data({"events": semantic, "sourceStatus": snapshot["sourceStatus"]})
        return brief(data["events"], 5)
    _, serve_times = timed(serve_once, min(args.runs, 2))

    rankings = {}
    for minutes in BUDGETS:
        rankings[str(minutes)] = [
            ranking_row("attention", brief(semantic, minutes), semantic, minutes),
            ranking_row("greedy", greedy(semantic, minutes), semantic, minutes),
            ranking_row("chronological", chronological(semantic, minutes), semantic, minutes),
        ]

    result = {
        "measuredAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "snapshotUpdated": snapshot.get("updated"),
        "articles": len(articles),
        "runs": args.runs,
        "semantic": {
            "events": len(semantic), "tiers": tier_counts(semantic),
            "multiSourceEvents": multi_source(semantic),
            "engine": semantic_stats,
            "seconds": [round(x, 3) for x in semantic_times],
            "medianSeconds": round(statistics.median(semantic_times), 3),
            "p95Seconds": round(percentile(semantic_times, .95), 3),
            "pythonPeakBytes": semantic_peak,
        },
        "lexical": {
            "events": len(lexical), "tiers": tier_counts(lexical),
            "multiSourceEvents": multi_source(lexical),
            "seconds": [round(x, 3) for x in lexical_times],
            "medianSeconds": round(statistics.median(lexical_times), 3),
            "p95Seconds": round(percentile(lexical_times, .95), 3),
            "pythonPeakBytes": lexical_peak,
        },
        "serveFiveMinuteBrief": {
            "seconds": [round(x, 3) for x in serve_times],
            "medianSeconds": round(statistics.median(serve_times), 3),
        },
        "rankings": rankings,
        "note": ("Tier relevance is system-generated, so NDCG/A-coverage are consistency "
                 "proxies, not human-judged quality. No clustering precision/recall without gold."),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("articles", "semantic", "lexical",
                                            "serveFiveMinuteBrief")}, ensure_ascii=True))


if __name__ == "__main__":
    main()
