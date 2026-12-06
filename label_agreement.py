"""Inter-annotator agreement and classifier error analysis for PRISM tiers.

Every label source here is AI-assisted, not human gold. The purpose of this
script is to bound what can honestly be claimed: if independent annotators
disagree on roughly a third of headlines, no classifier can be shown to exceed
that ceiling on this data, whatever its accuracy against any single annotator.

Usage:
    python -X utf8 label_agreement.py
    python -X utf8 label_agreement.py --json docs/evidence/agreement.json \
                                      --markdown docs/evidence/agreement.md
"""
import argparse
import itertools
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIERS = "ABC"
ANNOTATORS = {
    "existing": "data/diagnostic-labels.json",
    "gemma4-12b": "data/llm-labels-gemma4-12b.json",
    "qwen3.5-9b": "data/llm-labels-qwen3.5-9b.json",
    "prism-self-read": "data/labels-self.json",
}
# The shipped classifier's thresholds were tuned against `existing`; that annotator
# is a training target, not an independent reference.
TUNING_SOURCE = "existing"


def load_labels(path):
    payload = json.loads((ROOT / path).read_text(encoding="utf-8"))
    rows = payload.get("labels") or payload.get("rows") or []
    out = {}
    for row in rows:
        tier = row.get("tier")
        if tier in TIERS:
            out[row["id"]] = tier
    return out


def pairwise_agreement(labels):
    result = {}
    for a, b in itertools.combinations(sorted(labels), 2):
        shared = [i for i in labels[a] if i in labels[b]]
        agree = sum(labels[a][i] == labels[b][i] for i in shared)
        result[f"{a}~{b}"] = {
            "n": len(shared),
            "agree": agree,
            "rate": round(agree / len(shared), 4) if shared else None,
        }
    return result


def fleiss_kappa(labels, ids):
    """Fleiss' kappa for a fixed number of raters per item (missing votes skipped)."""
    names = sorted(labels)
    counted = [i for i in ids if all(i in labels[n] for n in names)]
    if not counted:
        return None, 0
    n_raters = len(names)
    counts = {i: Counter(labels[n][i] for n in names) for i in counted}
    n_items = len(counted)
    p_i = []
    for i in counted:
        total = sum(counts[i].values())
        p_i.append((sum(v * v for v in counts[i].values()) - total) / (total * (total - 1)))
    p_bar = sum(p_i) / n_items
    p_e = sum((sum(counts[i][t] for i in counted) / (n_items * n_raters)) ** 2 for t in TIERS)
    if p_e >= 1:
        return None, n_items
    return round((p_bar - p_e) / (1 - p_e), 4), n_items


def majority(labels, ids):
    """Majority tier per item; 'disputed' means no strict majority among the raters present."""
    names = sorted(labels)
    out = {}
    for i in ids:
        votes = Counter(labels[n][i] for n in names if i in labels[n])
        if not votes:
            continue
        top, count = votes.most_common(1)[0]
        out[i] = {"tier": top, "votes": dict(votes),
                  "disputed": count * 2 <= sum(votes.values())}
    return out


def classifier_predictions():
    """Production tier for each diagnostic id, using the shipped engine thresholds."""
    import numpy as np
    import engine

    vectors = np.load(ROOT / "data/diagnostic-vectors.npz")
    scores = vectors["classification"]
    labels = json.loads((ROOT / "data/diagnostic-labels.json").read_text(encoding="utf-8"))["labels"]
    preds = {}
    for row, scores_row in zip(labels, scores):
        preds[row["id"]] = engine.tier_from_scores(scores_row)[0]
    return preds


def score(preds, truth, ids):
    pairs = [(preds[i], truth[i]) for i in ids if i in preds and i in truth]
    if not pairs:
        return None
    correct = sum(p == t for p, t in pairs)
    confusion = {a: {b: 0 for b in TIERS} for a in TIERS}
    for p, t in pairs:
        confusion[t][p] += 1
    per_class = {}
    for tier in TIERS:
        support = sum(1 for _, t in pairs if t == tier)
        hit = sum(1 for p, t in pairs if t == tier and p == tier)
        per_class[tier] = {
            "support": support,
            "recall": round(hit / support, 4) if support else None,
        }
    return {
        "n": len(pairs),
        "accuracy": round(correct / len(pairs), 4),
        "confusionTruthToPred": confusion,
        "perClass": per_class,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", default=None)
    parser.add_argument("--markdown", default=None)
    args = parser.parse_args()

    labels = {name: load_labels(path) for name, path in ANNOTATORS.items()}
    labels = {name: rows for name, rows in labels.items() if rows}
    ids = sorted(set.intersection(*(set(rows) for rows in labels.values())))
    votes = majority(labels, ids)

    agreed = [i for i in ids if not votes[i]["disputed"]
              and len(votes[i]["votes"]) == 1]
    disputed = [i for i in ids if votes[i]["disputed"]]
    silver = {i: votes[i]["tier"] for i in ids if not votes[i]["disputed"]}

    kappa, kappa_n = fleiss_kappa(labels, ids)
    independent = {name: rows for name, rows in labels.items() if name != TUNING_SOURCE}
    kappa_ind, kappa_ind_n = fleiss_kappa(independent, ids)
    preds = classifier_predictions()
    reference = "prism-self-read"

    report = {
        "note": ("AI-assisted labels only. No human gold. Agreement bounds what any "
                 "accuracy claim can mean on this data."),
        "annotators": sorted(labels),
        "outOfTuningReference": reference,
        "items": len(ids),
        "unanimous": len(agreed),
        "unanimousRate": round(len(agreed) / len(ids), 4) if ids else None,
        "disputed": len(disputed),
        "fleissKappa": kappa,
        "fleissKappaItems": kappa_n,
        "fleissKappaIndependent": kappa_ind,
        "fleissKappaIndependentItems": kappa_ind_n,
        "fleissKappaIndependentRaters": sorted(independent),
        "pairwise": pairwise_agreement(labels),
        "labelCounts": {name: dict(Counter(rows[i] for i in ids)) for name, rows in labels.items()},
        "silverCounts": dict(Counter(silver.values())),
        "classifierVsSilver": score(preds, silver, ids),
        "classifierVsEach": {name: score(preds, rows, ids) for name, rows in labels.items()},
        "classifierVsReference": score(preds, labels.get(reference, {}), ids),
        "disputedIds": disputed,
    }

    if args.json:
        path = ROOT / args.json
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("written", path)

    if args.markdown:
        path = ROOT / args.markdown
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_markdown(report, votes), encoding="utf-8")
        print("written", path)

    summary = {k: report[k] for k in ("items", "unanimous", "unanimousRate", "disputed",
                                      "fleissKappa", "silverCounts", "pairwise")}
    summary["classifierVsSilver"] = report["classifierVsSilver"]
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def render_markdown(report, votes):
    raters = len(report["annotators"])
    lines = [
        "# Tier label agreement (AI-assisted, not human gold)",
        "",
        f"- Annotators: {', '.join(f'`{n}`' for n in report['annotators'])}",
        f"- Items labelled by all: **{report['items']}**",
        f"- Unanimous: **{report['unanimous']}** ({report['unanimousRate']:.1%})",
        f"- No strict majority: **{report['disputed']}**",
        f"- Fleiss' kappa, all {raters} raters, {report['fleissKappaItems']} items: "
        f"**{report['fleissKappa']}**",
        f"- Fleiss' kappa excluding the tuning target, "
        f"{report['fleissKappaIndependentItems']} items: "
        f"**{report['fleissKappaIndependent']}**",
        "",
        f"The classifier's thresholds were tuned against `existing`, so the honest "
        f"reference is **`{report['outOfTuningReference']}`**, which was labelled after "
        f"the tuning and from titles only.",
        "",
        "## Pairwise agreement",
        "",
        "| Pair | n | Agree | Rate |",
        "| --- | --- | --- | --- |",
    ]
    for pair, row in report["pairwise"].items():
        lines.append(f"| {pair} | {row['n']} | {row['agree']} | {row['rate']:.1%} |")
    lines += ["", "## Tier distribution", "", "| Annotator | A | B | C |", "| --- | --- | --- | --- |"]
    for name, counts in report["labelCounts"].items():
        lines.append(f"| {name} | {counts.get('A', 0)} | {counts.get('B', 0)} | {counts.get('C', 0)} |")
    counts = report["silverCounts"]
    lines.append(f"| silver majority | {counts.get('A', 0)} | {counts.get('B', 0)} | {counts.get('C', 0)} |")

    def confusion_block(title, block):
        if not block:
            return
        lines.extend([
            "", f"## {title}", "",
            f"n = {block['n']}, accuracy = **{block['accuracy']:.1%}**", "",
            "| truth \\ pred | A | B | C | recall |", "| --- | --- | --- | --- | --- |",
        ])
        for tier in TIERS:
            row = block["confusionTruthToPred"][tier]
            recall = block["perClass"][tier]["recall"]
            recall_text = f"{recall:.0%}" if recall is not None else "n/a"
            lines.append(f"| {tier} | {row['A']} | {row['B']} | {row['C']} | {recall_text} |")

    reference = report["outOfTuningReference"]
    if reference in report["classifierVsEach"]:
        confusion_block(f"Production classifier vs {reference} (out-of-tuning reference)",
                        report["classifierVsEach"][reference])
    confusion_block("Production classifier vs silver majority", report["classifierVsSilver"])
    for name in sorted(report["classifierVsEach"]):
        if name == reference:
            continue
        confusion_block(f"Production classifier vs {name}", report["classifierVsEach"][name])

    lines += [
        "",
        "## What this does and does not show",
        "",
        "- It shows how far three independent AI annotators agree on the same 104 headlines.",
        "- It does **not** establish human ground truth. A high score against one annotator is "
        "agreement with that model, not correctness.",
        "- The unanimous rate is a ceiling for any accuracy figure computed on this data: where "
        "annotators split, no prediction can be scored as simply right or wrong.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
