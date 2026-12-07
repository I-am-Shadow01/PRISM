"""Reproduce related-card candidate scan parity and timing (synthetic, offline)."""
import argparse
import json
from pathlib import Path
import statistics
import time

import numpy as np
from engine import _related_groups, RELATED_THRESHOLD

SEED = 20261207
SIZES = (120, 600, 1200)
REPEAT = 3


def exhaustive(semantic, groups, compatible):
    result = [dict() for _ in groups]
    for i, group in enumerate(groups):
        for j, other in enumerate(groups):
            if i == j:
                continue
            score = max(float(semantic[a,b]) for a in group for b in other if compatible(a,b)) if any(
                compatible(a,b) for a in group for b in other) else 0
            if score >= RELATED_THRESHOLD:
                result[i][j] = score
    return result


def sparse_scan(semantic, groups, compatible):
    membership = [0] * len(semantic)
    for group_index, group in enumerate(groups):
        for i in group:
            membership[i] = group_index
    return _related_groups(semantic, membership, compatible, len(groups))


def run():
    rng = np.random.default_rng(SEED)
    report = {
        "scope": "Synthetic related-card selection stage only; excludes clustering, model, I/O, and page rendering.",
        "seed": SEED,
        "rng": "NumPy default_rng",
        "numpy": np.__version__,
        "distribution": "Uniform [.18,.90), float32, mirror upper triangle into lower triangle",
        "groups": "Pair indices 6k and 6k+1; remaining indices singleton",
        "compatibility": "abs(i-j)%4 != 0",
        "threshold": RELATED_THRESHOLD,
        "repeats": REPEAT,
        "timeUnit": "milliseconds",
        "samples": [],
    }
    for n in SIZES:
        semantic = rng.uniform(.18,.90,(n,n)).astype(np.float32)
        lower = np.tril_indices(n,-1)
        semantic[lower] = semantic.T[lower]
        groups = [list(range(i,min(n,i+2))) if i % 6 == 0 else [i] for i in range(n) if i % 6 != 1]

        def compatible(i, j):
            return abs(i-j) % 4 != 0

        before, after = [], []
        for _ in range(REPEAT):
            start = time.perf_counter()
            exact = exhaustive(semantic, groups, compatible)
            before.append((time.perf_counter()-start)*1000)
            start = time.perf_counter()
            fast = sparse_scan(semantic, groups, compatible)
            after.append((time.perf_counter()-start)*1000)
            if exact != fast:
                raise AssertionError("Related-group outputs diverged")
        median_before, median_after = statistics.median(before), statistics.median(after)
        report["samples"].append({
            "rows": n, "groups": len(groups), "outputParity": True,
            "beforeRuns": [round(v, 3) for v in before], "afterRuns": [round(v, 3) for v in after],
            "beforeMedian": round(median_before, 3), "afterMedian": round(median_after, 3),
            "speedup": round(median_before/median_after, 2),
        })
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    rendered = json.dumps(run(), indent=2)
    if args.output:
        args.output.write_text(rendered+"\n", encoding="utf-8")
    print(rendered)
