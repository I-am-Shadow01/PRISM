# Latency and ranking-proxy benchmark — updated 2026-12-06

Reproduced with `python benchmark.py --runs 3` on the local Windows machine after
`python prism.py ingest`. Raw output: `data/benchmark.json` (gitignored). This is
software measurement, not a human-relevance benchmark. Three warm 3-run batches
have been recorded (2026-12-05 ×2, 2026-12-06 ×1); the latest is shown, with the
observed range across batches.

## Snapshot

- 347 retained article metadata records, 8 configured sources, 6 connected.
- Semantic engine: 303 events, A 191 / B 103 / C 9, 39 multi-source events.
- Lexical baseline: 333 events, A 30 / B 299 / C 4, 12 multi-source events.
- All article IDs and canonical URLs were unique; 0 missing publication dates.

## Latency and memory

| Measurement | Median | p95 | Notes |
|---|---:|---:|---|
| Semantic build (warm embedding cache) | 3.330 s | 3.490 s | latest batch; 3.33–3.97 s median across three 3-run batches |
| Lexical build | 3.332 s | 3.706 s | latest batch; 3.33–3.89 s median across batches |
| 5-minute brief after serving checks | 0.011 s | — | in-process, same generation; 0.011–0.016 s across batches |
| Semantic Python peak | — | — | 11.9 MB `tracemalloc` peak |
| Lexical Python peak | — | — | 8.0 MB `tracemalloc` peak |

`tracemalloc` was run separately because it inflates allocation-heavy timings.
These are three local runs, not production percentiles. The pairwise grouping
loop is quadratic in the working set; do not extrapolate to 10,000 articles/day.

## Equal-budget ranking proxy

Relevance is the system's own tier (`A=3, B=1, C=0`), so these numbers measure
internal consistency and cost behaviour, **not** NDCG against human judgments.
Chronological selection does not suppress C; attention and greedy do.

| Budget | Method | Cards | Cost s | Score sum | NDCG proxy | A coverage proxy |
|---:|---|---:|---:|---:|---:|---:|
| 3 min | attention | 5 | 180 | 339.30 | 0.8875 | 0.0209 |
| 3 min | greedy | 4 | 171 | 331.50 | 1.0000 | 0.0209 |
| 3 min | chronological | 4 | 180 | 269.64 | 0.7889 | 0.0157 |
| 5 min | attention | 8 | 300 | 573.78 | 0.9316 | 0.0366 |
| 5 min | greedy | 7 | 300 | 529.36 | 0.9215 | 0.0314 |
| 5 min | chronological | 6 | 283 | 368.31 | 0.7246 | 0.0209 |
| 10 min | attention | 15 | 600 | 1154.99 | 1.0000 | 0.0785 |
| 10 min | greedy | 13 | 589 | 1054.37 | 1.0000 | 0.0681 |
| 10 min | chronological | 13 | 591 | 722.61 | 0.6005 | 0.0314 |
| 15 min | attention | 22 | 900 | 1696.50 | 1.0000 | 0.1152 |
| 15 min | greedy | 20 | 899 | 1562.21 | 0.9723 | 0.0995 |
| 15 min | chronological | 20 | 899 | 1187.19 | 0.6388 | 0.0576 |

Interpretation limits:

- 191 of 303 events are labelled A, so A-coverage is diluted and the tier label
  is not calibrated. A small coverage figure does not mean only a few important
  events exist.
- NDCG proxy can reach 1.0 when the selected cards are all A-labelled; that is
  a property of the classifier, not proof of user value.
- No clustering precision/recall/F1 is reported: there is no human event gold.
- No reading-time, comprehension, cognitive-load or real-user data was collected.
