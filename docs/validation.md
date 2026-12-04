# Development evidence — 2026-12-04

Real local ingestion at 23:18 ICT: 120 article metadata records, 112 clusters,
69 A / 37 B / 6 C. Five feeds yield usable items; Thailand.go.th is stale
(last published 8 Sep); Isra returns no items. Four feeds are recent.
RSS success is not source reliability or reuse authorization.
Latest build 4.406 seconds with 148 cached embeddings, one new embedding.
Earlier cold build: 9.565 s for 148 embeddings; repeat: 1.254 s with 148 hits.
Timing is wall time, not a percentile benchmark.

## Diagnostic, not independent benchmark

Frozen 104 initial event titles, AI-assisted labels: A48, B46, C10.
SHA-256 of local data/baseline-events.json:
cdf5eab26a17ba9282a2416147ebdb865ca81b22ea500647a80271717b00ce20.
The snapshot is excluded from Git pending publisher reuse review.
Results saved locally to data/diagnostic-report.json and diagnostic-labels.json.

| Method | Macro-F1 | A recall | C recall | A wrongly C |
|---|---:|---:|---:|---:|
| Character n-gram | 0.3321 | 10.42% | 10% | 0/48 |
| E5 raw | 0.5739 | 75% | 90% | 6/48 |
| E5 margin 0.035 | 0.6486 | 81.25% | 40% | 0/48 |

The margin was selected on these same data. C precision 4/4 is an unstable
estimate. Never report these results as human-annotated, held-out, production
accuracy, 80% noise reduction, or zero real-world risk. Pair diagnostic:
7 of 11 known likely equivalent title pairs exceed .92 similarity; zero other
pairs detected, but negatives were not independently exhaustively annotated.
Not event-clustering precision/recall/F1.

## Independent evaluation protocol

1. Freeze new date-disjoint news samples and stable article IDs before tuning.
2. Two independent Thai reviewers label A/B/C/uncertain and event identity
   without seeing model results; adjudicate disagreements and report Cohen's kappa.
3. Lock thresholds, run all baselines and report confusion matrices,
   macro-F1, A recall, C precision/recall, A-to-C suppression with sample counts.
4. Evaluate grouping on event-separated test splits with pairwise precision/recall.
5. Report ranking NDCG and important information coverage at matched reading cost.
6. Recruit at least 20 consenting participants if feasible; use equal conditions,
   counterbalanced packet order, anonymous study files. No personal identifiers.
   The included study tests headline source-finding time/accuracy only, not overall
   comprehension. Extend with independently authored comprehension questions
   and normal browsing baseline; do not treat scripted browser runs as people.

Human participants: 0. No measured user benefit yet. No public deployment.

## Actual browser verification

At 23:23 ICT: 120 records, 112 clusters, 5 usable feeds; 148 embedding
cache hits / 1 miss, 2.809 s build. 9 unit tests passed, including 50
random knapsack comparisons against exhaustive search and expiry handling.
Playwright / installed Chrome passed desktop 1440x900 and mobile 390x844:
API health, unique IDs, all four budgets, C and all tabs, evidence links,
search, read-to-delta, consent and two study rounds. No page errors or
horizontal overflow. Screenshots were reviewed and hero height reduced;
retested successfully. Evidence files in data/evidence/ are private local
artifacts. Automated study interactions were not saved as participant results.

CAP notices use original sent/expiry/area fields and explicit reference
chains, not generic alert titles as identity. No independent signature validation.
