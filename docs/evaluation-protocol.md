# Prospective held-out evaluation

This workflow does not fetch news, update the server, use diagnostic labels, or claim
human performance before annotations exist. All generated files are local under
`data/eval/` (gitignored); retain them privately. Do not distribute source material
before checking reuse permission.

## Procedure

1. Finish development first; include every article examined during development
   in a metadata-only snapshot with an `articles` array. The existing
   `data/baseline-snapshot.json` alone is insufficient if later development
   snapshots were inspected. Use the union of those articles (deduplicated by
   ID/canonical URL); include the current snapshot when applicable.
2. Freeze the implementation prospectively. The lock hashes development data
   and evaluation/engine source files; changing them requires a new lock.
   Publication dates use Asia/Bangkok. Only articles published after two
   complete intervening dates after both lock and development cutoff qualify.
   Unknown/future dates and IDs/canonical URLs already in development are
   excluded. This reduces leakage; recurring events still require human review.
3. Capture a later candidate snapshot through the normal authorized workflow.
   Retain the entire eligible cohort; do not cherry-pick titles. Freeze and run
   model predictions before sharing the blind annotation files.
4. Have two independent Thai-speaking human reviewers label every record
   separately. Reviewers may open original links when necessary; do not show
   model predictions, diagnostic labels, or each other's files. Use anonymous
   pseudonyms, no personal information.
5. An independent adjudicator resolves disagreements without model predictions,
   assigns final event IDs, and checks events against development headlines.
   Confirm overlaps; a positive overlap excludes the entire gold event.
   Record unresolved labels as U and unresolved event identities as null.
   Do not relabel or tune after viewing results; a subsequent evaluation
   requires a new prospective lock.
6. Import the completed JSON and produce the report. Archive lock, freeze,
   predictions, all annotation files and report; SHA-256 detects accidental
   changes, not dishonest editing or an independently verified timestamp.

Commands from project root (choose a unique output prefix each run):

```powershell
python evaluation.py lock data/eval/development.json data/eval/run-lock.json
# On a later eligible date, using an already captured snapshot:
python evaluation.py freeze data/eval/run-lock.json data/eval/candidate.json data/eval/run-frozen.json
python evaluation.py predict data/eval/run-frozen.json data/eval/run-predictions.json
python evaluation.py export data/eval/run-frozen.json reviewer-1 reviewer data/eval/reviewer-1.json
python evaluation.py export data/eval/run-frozen.json reviewer-2 reviewer data/eval/reviewer-2.json
python evaluation.py export data/eval/run-frozen.json adjudicator adjudicator data/eval/adjudicator.json
# Humans complete separate annotation files and set human:true themselves.
python evaluation.py evaluate data/eval/run-frozen.json data/eval/run-predictions.json data/eval/reviewer-1.json data/eval/reviewer-2.json data/eval/adjudicator.json data/eval/run-report.json
python -m unittest -v test_evaluation
```

## Operational caution after the lock

Once the lock exists, do not browse or develop against newer snapshots. When the
eligible date arrives, run the normal authorized ingestion, copy
`data/snapshot.json` to `data/eval/candidate-<date>.json` without opening the
titles, then run `freeze` and `predict` before exporting reviewer files. If you
inspect a newer snapshot during development, add it to the development union and
create a new lock; otherwise the held-out set is contaminated.

## Annotation rubric

* A: clear public consequence, actionable information, civic accountability,
  health/safety, meaningful educational, economic or scientific opportunity.
* B: general contextual information or specific audience interest.
* C: private-person gossip, engagement bait or low-public-value sensationalism;
  do not assign C solely because content is about entertainment, crime or sport.
* U: insufficient evidence, ambiguous public value or unresolved disagreement.
* Event identity: use the same arbitrary local string for accounts of the same
  specific occurrence, decision or official notice. Distinguish a general
  topic from a specific event. Unrelated reports receive distinct identifiers;
  null means unresolved, not singleton. Reviewer group names need not match.
* Adjudicator: review the two completed annotations and development reference;
  set overlapsDevelopment true for any same-event continuation or recycled
  report seen in development. If overlap cannot be ruled out, conservatively
  flag it. Review the full original metadata/links as needed. Set human:true
  only if the named human performed the annotation.

## Metrics and limits

- Classification: predicted event tier projected onto constituent articles;
  adjudicated A/B/C only. Report confusion, per-class support, precision,
  recall, F1, macro-F1, A-to-C and A/B-to-C count/rate. A-to-C specifically
  measures false tier suppression; freshness exclusion is separate.
- Pairwise clustering: all unordered pairs of adjudicated event-known articles,
  including singleton groups. Report TP/FP/FN/TN, precision, recall and F1.
  Reviewer agreement uses Cohen's kappa for tiers (including U) and pairwise
  same-event judgments where both reviewer event IDs are known. Denominator
  zero is null, not perfect. An event-unknown article is omitted from pairwise
  metrics, with its count reported.
- Ranking: NDCG@5/10/20 against ideal distinct gold events. Fixed relevance
  A=3, B=1, C=0 and exponential DCG. Credit only the displayed representative
  article's gold event; repeated reports of that event yield zero additional
  gain. Unknown representatives yield zero (conservative) and are counted.
  Compare score order and chronology over the same predicted groups, for both
  semantic and lexical methods.
- Equal attention cap: actual score knapsack versus chronological greedy
  selection at 3/5/10/15 minutes, using each method's own estimated card costs
  and freshness eligibility. Chronological baseline does not suppress C.
  Report actual seconds, distinct gold A event coverage and NDCG at the
  returned count. Cross-method costs are not measured reading times;
  this is not human comprehension evidence. NDCG@different returned lengths
  is not directly comparable without the coverage and cost figures.
- Model inference uses a temporary independent engine cache and frozen capture
  clock; no live event IDs or cache state reused. The code hashes and model
  revision do not hash downloaded model bytes or prove human identity.

## Current evidence

On 5 Dec 2026, a development-union snapshot was built from the stored 105-article
baseline and the then-current 347-article live snapshot, deduplicated by ID and
canonical URL: 352 articles. After the final code change, the prospective lock was
regenerated on 6 Dec 2026 at `data/eval/lock-2026-12-06.json`. Its earliest
eligible test date is **2026-12-09 ICT**, and its code fingerprint covers
`prism.py`, `engine.py`, `semantic.py`, `evaluation.py` and `requirements.txt`.
Changing those files requires a new lock. The earlier 5 Dec lock is superseded
because its code fingerprint no longer matches.

A freeze dry run against the live snapshot before that lock was rejected because
the candidate snapshot predated the lock. No eligible held-out cohort can exist
before 2026-12-09 ICT, one day before hand-in. The earlier 120-article snapshot
that produced the "112 semantic / 117 lexical" smoke figures is not stored
anywhere in the repo; those figures are not reproducible and must not be cited as
current evidence.

**No independent human annotations or held-out performance metrics are available
yet.** Unit-test fixtures are only software checks and must never be included as
study evidence. A completed human evaluation is **not expected before
submission**. To complete the protocol later: capture a snapshot on or after
2026-12-09, retain the whole eligible cohort without inspecting titles, run
`freeze` and `predict`, then recruit two independent Thai-speaking reviewers plus
an adjudicator. The `evaluate` command correctly refuses to produce a report
without three distinct human attestations.
