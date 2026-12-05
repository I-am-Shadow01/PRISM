"""Offline, blinded held-out evaluation. No ingestion or shared-data writes."""
import argparse
import datetime as dt
import hashlib
import json
import math
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
ICT = dt.timezone(dt.timedelta(hours=7))
TIERS = ("A", "B", "C")
GAINS = {"A": 3, "B": 1, "C": 0}
# Two complete intervening Bangkok dates; the minimum separation is >48h.
GAP_DAYS = 2
BUDGETS = (3, 5, 10, 15)
CODE_FILES = ("prism.py", "engine.py", "semantic.py", "evaluation.py", "requirements.txt")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    # Refuse overwrite to preserve audit trail. All outputs belong in data/eval.
    path = Path(path).resolve()
    require(path.is_relative_to((ROOT / "data/eval").resolve()),
            "Output must be in data/eval")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def seal(value):
    return {**value, "sha256": digest(value)}


def verify(value, kind):
    require(value.get("kind") == kind, "Expected " + kind)
    require(value.get("sha256") == digest({k: v for k, v in value.items() if k != "sha256"}),
            kind + " hash mismatch")


def code_fingerprint():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in CODE_FILES}


def timestamp(value):
    try:
        d = dt.datetime.fromisoformat(value)
        return d.astimezone(dt.timezone.utc) if d.tzinfo is not None else None
    except (ValueError, TypeError, OverflowError):
        return None


def date(value):
    parsed = timestamp(value)
    return parsed.astimezone(ICT).date() if parsed else None


def identities(row):
    # The persisted URL is canonicalized by ingestion.
    from prism import canonical
    return row["id"], canonical(row["url"])


def index_articles(rows):
    ids, urls = set(), set()
    for row in rows:
        require(all(isinstance(row.get(k), str) and row[k].strip()
                    for k in ("id", "title", "url")), "Missing article identity")
        i, u = identities(row)
        require(i not in ids and u not in urls, "Duplicate article ID or URL")
        ids.add(i)
        urls.add(u)
    return ids, urls


def blind_row(row):
    return {k: row.get(k) for k in ("id", "title", "url", "published", "sourceId", "publisher", "sourceType")}


def make_lock(development, locked_at, fingerprint):
    rows = development["articles"]
    require(bool(rows), "Empty development snapshot")
    index_articles(rows)
    days = [date(r.get("published")) for r in rows]
    known_days = [d for d in days if d]
    lock_day = date(locked_at)
    require(lock_day is not None and bool(known_days), "No known development date")
    cutoff = max(lock_day, max(known_days))
    return seal({"kind": "prism-eval-lock-v1", "lockedAt": locked_at,
                 "developmentDigest": digest(development), "code": fingerprint,
                 "lastDevelopmentDateICT": max(known_days).isoformat(),
                 "earliestTestDateICT": (cutoff + dt.timedelta(days=GAP_DAYS + 1)).isoformat(),
                 "development": [blind_row(r) for r in rows]})


def freeze(lock, candidate, fingerprint):
    verify(lock, "prism-eval-lock-v1")
    require(lock["code"] == fingerprint, "Code changed since lock; create a new prospective lock")
    observed = timestamp(candidate.get("updated"))
    require(observed is not None and observed >= timestamp(lock["lockedAt"]),
            "Candidate snapshot predates lock or lacks updated timestamp")
    rows = candidate["articles"]
    index_articles(rows)
    dev_ids, dev_urls = index_articles(lock["development"])
    earliest = dt.date.fromisoformat(lock["earliestTestDateICT"])
    excluded = Counter()
    selected = []
    for row in rows:
        ident, url = identities(row)
        published = timestamp(row.get("published"))
        if ident in dev_ids or url in dev_urls:
            excluded["developmentIdentity"] += 1
        elif published is None:
            excluded["unknownDate"] += 1
        elif published > observed:
            excluded["futureDate"] += 1
        elif date(row["published"]) < earliest:
            excluded["beforeTestWindow"] += 1
        else:
            selected.append(row)
    require(selected, "No eligible held-out articles: " + json.dumps(dict(excluded)))
    return seal({"kind": "prism-eval-frozen-v1", "lockSha256": lock["sha256"],
                 "code": fingerprint, "asOf": candidate["updated"],
                 "earliestTestDateICT": lock["earliestTestDateICT"],
                 "candidateDigest": digest(candidate), "excluded": dict(excluded),
                 "development": lock["development"],
                 "articles": sorted(selected, key=lambda r: r["id"])})


def export_annotations(frozen, reviewer, role):
    verify(frozen, "prism-eval-frozen-v1")
    require(isinstance(reviewer, str) and reviewer.strip(), "Reviewer pseudonym required")
    require(role in ("reviewer", "adjudicator"), "Invalid annotation role")
    result = {"kind": "prism-eval-annotation-v1", "snapshotSha256": frozen["sha256"],
              "reviewer": reviewer, "role": role, "human": None,
              "rows": [{**blind_row(r), "tier": None, "event": None,
                        **({"overlapsDevelopment": None} if role == "adjudicator" else {})}
                       for r in frozen["articles"]]}
    if role == "adjudicator":
        # No model predictions; explicit event overlap review against dev headlines.
        result["developmentReference"] = frozen["development"]
    return result


def import_annotations(frozen, annotation, role):
    verify(frozen, "prism-eval-frozen-v1")
    require(annotation.get("kind") == "prism-eval-annotation-v1" and
            annotation.get("snapshotSha256") == frozen["sha256"], "Wrong annotation snapshot")
    require(annotation.get("role") == role and annotation.get("human") is True and
            isinstance(annotation.get("reviewer"), str) and annotation["reviewer"].strip(),
            "Human reviewer/role attestation required")
    expected = {r["id"]: blind_row(r) for r in frozen["articles"]}
    result = {}
    for row in annotation["rows"]:
        i = row["id"]
        require(i in expected and i not in result, "Unknown or duplicate annotation ID")
        require(blind_row(row) == expected[i], "Annotation metadata changed")
        require(row.get("tier") in (*TIERS, "U"), "Invalid or missing tier (use U if uncertain)")
        event = row.get("event")
        require(event is None or (isinstance(event, str) and event.strip() and event == event.strip()),
                "Event must be a nonempty local identifier or null if unknown")
        require("event" in row, "Missing event field")
        if role == "adjudicator":
            require(type(row.get("overlapsDevelopment")) is bool, "Review development overlap explicitly")
        result[i] = row
    require(set(result) == set(expected), "Incomplete annotations")
    return result


def ratio(n, d):
    return n / d if d else None


def kappa(pairs):
    pairs = list(pairs)
    n = len(pairs)
    if not n:
        return {"n": 0, "agreement": None, "kappa": None}
    a, b = map(Counter, zip(*pairs))
    observed = sum(x == y for x, y in pairs) / n
    expected = sum(a[k]*b[k] for k in a.keys() | b.keys()) / (n*n)
    return {"n": n, "agreement": observed,
            "kappa": (observed-expected)/(1-expected) if expected < 1 else None}


def choose2(n):
    return n * (n-1) // 2


def pairwise(gold, pred):
    # Contingency counts avoid enumerating O(n^2) negative pairs.
    require(set(gold) == set(pred), "Pairwise IDs differ")
    groups_g, groups_p = Counter(gold.values()), Counter(pred.values())
    joint = Counter((gold[i], pred[i]) for i in gold)
    tp = sum(choose2(n) for n in joint.values())
    positive_g = sum(choose2(n) for n in groups_g.values())
    positive_p = sum(choose2(n) for n in groups_p.values())
    total = choose2(len(gold))
    p, r = ratio(tp, positive_p), ratio(tp, positive_g)
    tn = total-positive_g-positive_p+tp
    observed = ratio(tp+tn, total)
    expected = ((positive_g*positive_p+(total-positive_g)*(total-positive_p))/total**2
                if total else None)
    return {"nArticles": len(gold), "nPairs": total, "tp": tp, "fp": positive_p-tp,
            "fn": positive_g-tp, "tn": tn, "precision": p, "recall": r,
            "f1": ratio(2*tp, positive_g+positive_p),
            "kappa": (observed-expected)/(1-expected)
            if expected is not None and expected < 1 else None}


def classification(gold, pred):
    require(set(gold) == set(pred), "Classification IDs differ")
    confusion = {g: {p: 0 for p in TIERS} for g in TIERS}
    for i, label in gold.items():
        confusion[label][pred[i]] += 1
    per_class = {}
    for tier in TIERS:
        tp = confusion[tier][tier]
        actual = sum(confusion[tier].values())
        predicted = sum(confusion[g][tier] for g in TIERS)
        p, r = ratio(tp, predicted), ratio(tp, actual)
        # Undefined precision remains null; supported classes with no predictions have F1=0.
        per_class[tier] = {"support": actual, "predicted": predicted, "precision": p, "recall": r,
                           "f1": ratio(2*tp, actual+predicted)}
    fs = [per_class[t]["f1"] for t in TIERS]
    a, b = per_class["A"]["support"], per_class["B"]["support"]
    ac, bc = confusion["A"]["C"], confusion["B"]["C"]
    return {"n": len(gold), "confusion": confusion, "perClass": per_class,
            "macroF1": sum(fs)/3 if all(x is not None for x in fs) else None,
            "falseSuppression": {"AtoC": ac, "A": a, "AtoCRate": ratio(ac,a),
                                 "ABtoC": ac+bc, "AB": a+b, "ABtoCRate": ratio(ac+bc,a+b)}}


def event_index(events, ids):
    groups, tiers = {}, {}
    for n, event in enumerate(events):
        require(event["tier"] in TIERS and bool(event["sources"]), "Invalid predicted event")
        require(math.isfinite(event["score"]), "Nonfinite score")
        for row in event["sources"]:
            i = row["id"]
            require(i in ids and i not in groups, "Missing, unknown or duplicate predicted article")
            groups[i], tiers[i] = n, event["tier"]
    require(set(groups) == ids, "Predictions do not cover the entire frozen snapshot")
    return groups, tiers


def event_relevance(gold):
    relevance = {}
    for row in gold.values():
        group, tier = row["event"], row["tier"]
        if group is not None and tier in TIERS:
            relevance[group] = max(relevance.get(group, 0), GAINS[tier])
    return relevance


def dcg(gains):
    return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(gains))


def ranking(events, gold, k):
    relevance = event_relevance(gold)
    seen, gains = set(), []
    unjudged = 0
    for event in events[:k]:
        # Evaluate the displayed headline, rather than credit hidden merged sources.
        row = gold.get(event["sources"][0]["id"])
        group = row["event"] if row else None
        if not row or row["tier"] == "U" or group not in relevance:
            unjudged += 1
        gains.append(relevance[group] if row and row["tier"] != "U" and
                     group in relevance and group not in seen else 0)
        if row and row["tier"] != "U" and group in relevance:
            seen.add(group)
    ideal = dcg(sorted(relevance.values(), reverse=True)[:k])
    return {"k": k, "returned": len(gains), "unjudged": unjudged,
            "dcg": dcg(gains), "idealDcg": ideal, "ndcg": ratio(dcg(gains),ideal),
            "importantEventsCovered": sum(relevance[g] == GAINS["A"] for g in seen),
            "importantEventsTotal": sum(g == GAINS["A"] for g in relevance.values()),
            "importantCoverage": ratio(sum(relevance[g] == GAINS["A"] for g in seen),
                                       sum(g == GAINS["A"] for g in relevance.values()))}


def cost(event):
    return max(1, int(event.get("costSeconds", event["minutes"]*60)))


def chronological_budget(events, minutes):
    remaining = minutes*60
    selected = []
    for event in events:
        if event.get("fresh", True) and cost(event) <= remaining:
            selected.append(event)
            remaining -= cost(event)
    return selected


def evaluate_predictions(frozen, predictions, first, second, adjudication):
    verify(frozen, "prism-eval-frozen-v1")
    verify(predictions, "prism-eval-predictions-v1")
    require(predictions["snapshotSha256"] == frozen["sha256"] and
            predictions["code"] == frozen["code"], "Prediction provenance mismatch")
    a = import_annotations(frozen, first, "reviewer")
    b = import_annotations(frozen, second, "reviewer")
    c = import_annotations(frozen, adjudication, "adjudicator")
    require(len({x["reviewer"].strip().casefold() for x in (first, second, adjudication)}) == 3,
            "Two distinct reviewers and an independent adjudicator required")
    common = [i for i in a if a[i]["event"] is not None and b[i]["event"] is not None]
    overlap_groups = {r["event"] for r in c.values() if r["overlapsDevelopment"] and r["event"] is not None}
    gold = {i:r for i,r in c.items() if not r["overlapsDevelopment"] and r["event"] not in overlap_groups}
    gold_tiers = {i:r["tier"] for i,r in gold.items() if r["tier"] in TIERS}
    gold_groups = {i:r["event"] for i,r in gold.items() if r["event"] is not None}
    require(bool(gold), "All adjudicated articles overlap development")
    result = {"kind": "prism-eval-report-v1", "snapshotSha256": frozen["sha256"],
              "predictionSha256": predictions["sha256"],
              "annotationDigests": [digest(x) for x in (first, second, adjudication)],
              "nFrozen": len(c), "nExcludedDevelopmentEvent": len(c)-len(gold),
              "nUnknownTier": len(gold)-len(gold_tiers),
              "nUnknownEvent": len(gold)-len(gold_groups),
              "reviewerAgreement": {"tier": kappa((a[i]["tier"], b[i]["tier"]) for i in a),
                                    "event": pairwise({i:a[i]["event"] for i in common},
                                                      {i:b[i]["event"] for i in common})},
              "methods": {}}
    from prism import brief
    require(set(predictions["methods"]) == {"semantic", "lexical"}, "Required methods missing")
    for method, events in predictions["methods"].items():
        groups, tiers = event_index(events, set(c))
        # Ignore predicted cards with no held-out articles; partial merged cards remain
        # and may be unjudged if their displayed headline overlaps development.
        ranked = [e for e in events if any(r["id"] in gold for r in e["sources"])]
        chronological = sorted(ranked, key=lambda e:(e["published"] or "", e["id"]), reverse=True)
        result["methods"][method] = {
            "classification": classification(gold_tiers, {i:tiers[i] for i in gold_tiers}),
            "clustering": pairwise(gold_groups, {i:groups[i] for i in gold_groups}),
            "ranking": {"score": [ranking(ranked,gold,k) for k in (5,10,20)],
                        "chronological": [ranking(chronological,gold,k) for k in (5,10,20)]},
            "briefs": {}}
        for minutes in BUDGETS:
            choices = {"score": brief(ranked,minutes),
                       "chronological": chronological_budget(chronological,minutes)}
            result["methods"][method]["briefs"][str(minutes)] = {
                name: {**ranking(selected,gold,len(selected)), "costSeconds": sum(map(cost,selected))}
                for name,selected in choices.items()}
    return seal(result)


def predict(frozen, fingerprint):
    verify(frozen, "prism-eval-frozen-v1")
    require(frozen["code"] == fingerprint, "Code changed since lock")
    from prism import cluster
    import engine
    from copy import deepcopy

    # Freeze freshness and alert-derived utility at the capture instant. Do not
    # monkeypatch datetime globally or reuse production embedding/event caches.
    as_of = timestamp(frozen["asOf"])
    class FrozenDateTime(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return as_of.astimezone(tz) if tz is not None else as_of.replace(tzinfo=None)
    frozen_dt = SimpleNamespace(**{k:getattr(dt,k) for k in dir(dt) if not k.startswith("__")})
    frozen_dt.datetime = FrozenDateTime
    with tempfile.TemporaryDirectory(prefix="prism-eval-") as tmp:
        with patch.object(engine, "DATA", Path(tmp)), patch.object(engine, "dt", frozen_dt):
            semantic, stats = engine.build(deepcopy(frozen["articles"]))
    lexical = cluster(deepcopy(frozen["articles"]))
    ids = {r["id"] for r in frozen["articles"]}
    for events in (semantic, lexical):
        event_index(events, ids)
    # Store only the predictions needed for scoring; full article metadata stays frozen.
    fields = ("id", "tier", "score", "published", "fresh", "costSeconds", "minutes")
    methods = {name:[{**{k:e[k] for k in fields if k in e},
                      "sources":[{"id":r["id"]} for r in e["sources"]]} for e in events]
               for name,events in (("semantic",semantic),("lexical",lexical))}
    return seal({"kind": "prism-eval-predictions-v1", "snapshotSha256": frozen["sha256"],
                 "code": fingerprint, "engine": stats, "methods": methods})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    lock = sub.add_parser("lock")
    lock.add_argument("development")
    lock.add_argument("output")
    fr = sub.add_parser("freeze")
    fr.add_argument("lock")
    fr.add_argument("candidate")
    fr.add_argument("output")
    pr = sub.add_parser("predict")
    pr.add_argument("frozen")
    pr.add_argument("output")
    ex = sub.add_parser("export")
    ex.add_argument("frozen")
    ex.add_argument("reviewer")
    ex.add_argument("role", choices=["reviewer", "adjudicator"])
    ex.add_argument("output")
    ev = sub.add_parser("evaluate")
    for name in ("frozen", "predictions", "reviewer1", "reviewer2", "adjudication", "output"):
        ev.add_argument(name)
    args = p.parse_args()
    try:
        if args.command == "lock":
            value = make_lock(load(args.development), dt.datetime.now(dt.timezone.utc).isoformat(), code_fingerprint())
        elif args.command == "freeze":
            value = freeze(load(args.lock), load(args.candidate), code_fingerprint())
        elif args.command == "predict":
            value = predict(load(args.frozen), code_fingerprint())
        elif args.command == "export":
            value = export_annotations(load(args.frozen), args.reviewer, args.role)
        else:
            inputs = [load(getattr(args,n)) for n in
                      ("frozen", "predictions", "reviewer1", "reviewer2", "adjudication")]
            require(inputs[0]["code"] == code_fingerprint(), "Scoring code changed since lock")
            value = evaluate_predictions(*inputs)
        save(args.output, value)
    except (ValueError, KeyError, TypeError, OSError) as error:
        p.error(str(error))
    print(args.output)


if __name__ == "__main__":
    main()
