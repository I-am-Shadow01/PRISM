"""Score volunteered anonymous test exports. No data is sent outside this command."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

CAP = 90_000
CASES = ("meta", "sqlite", "bank", "chud")
METHODS = ("prism", "lens", "chatgpt", "gemini")


def report(packets):
    groups = Counter()
    ids = set()
    per_method = {k: [] for k in METHODS}
    for packet in packets:
        subject, group = packet.get("participant"), packet.get("group")
        items = packet.get("observations") or []
        if (packet.get("protocol") != "prism-evidence-v1" or not isinstance(subject, str) or not subject
                or subject in ids or type(group) is not int or not 0 <= group < 4 or len(items) != 4):
            raise ValueError("invalid or duplicate participant packet")
        group_cases = set()
        for item in items:
            cid = item.get("case")
            if cid not in CASES or cid in group_cases:
                raise ValueError("missing or duplicate case")
            group_cases.add(cid)
            method = METHODS[CASES.index(cid) ^ group]
            if method != item.get("method"):
                raise ValueError("method assignment mismatch")
            time_ms = item.get("elapsedMs")
            flags = [item.get(k) for k in ("answerCorrect", "sourceCorrect", "complete")]
            if type(time_ms) is not int or not 0 <= time_ms <= CAP or any(type(v) is not bool for v in flags):
                raise ValueError("invalid timing or result")
            if flags[2] and not (flags[0] and flags[1]):
                raise ValueError("complete without a correct answer and source")
            completed = all(flags)
            per_method[method].append((time_ms if completed else CAP, completed))
        ids.add(subject)
        groups[group] += 1
    methods = {}
    for method, rows in per_method.items():
        if rows:
            methods[method] = {"correctWithSource": sum(ok for _, ok in rows), "attempts": len(rows),
                               "medianMs": median(t for t, _ in rows)}
    balanced = len(groups) == 4 and len(set(groups.values())) == 1
    passed = None
    if balanced:
        ours = methods["prism"]
        passed = all(ours["correctWithSource"] >= other["correctWithSource"] and
                     10 * ours["medianMs"] <= 7 * other["medianMs"]
                     for key, other in methods.items() if key != "prism")
    return {"n": len(ids), "groups": dict(groups), "methods": methods,
            "pilotGate": "pass" if passed is True else "not-passed" if passed is False else "insufficient-balanced-results"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("exports", nargs="+")
    args = parser.parse_args()
    packets = [json.loads(Path(p).read_text(encoding="utf-8")) for p in args.exports]
    print(json.dumps(report(packets), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
