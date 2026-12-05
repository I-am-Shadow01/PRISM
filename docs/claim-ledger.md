# Claim ledger — 2026-12-06

Every externally visible claim should map to a stored artifact and an honest
status. Status vocabulary:

- **MEASURED-SOFTWARE** — reproducible local software behaviour.
- **AI-DIAGNOSTIC** — in-sample labels from one AI assistant; not human gold.
- **HYPOTHESIS** — a product bet with no user evidence yet.
- **NOT MEASURED** — do not present as a result.
- **BLOCKED** — requires a human, a licence or an authorization.

| Claim | Status | Evidence / caveat |
|---|---|---|
| PRISM groups and ranks Thai news headlines under a finite reading budget | MEASURED-SOFTWARE | `benchmark.py`, `data/benchmark.json`; 347 records → 303 events on 2026-12-05 |
| The brief respects the selected budget | MEASURED-SOFTWARE | `browser_test.py` asserts summed cost ≤ 3/5/10/15 min; 24 unit tests include randomized knapsack vs exhaustive search |
| Grouping is explainable and shows sources | MEASURED-SOFTWARE | Browser E2E opens evidence panel and original links; UI shows reason text |
| Low-value items are de-prioritised, not censored | MEASURED-SOFTWARE | C tab reachable in browser test and matches full C count; C excluded only from brief |
| Freshness and source-check age are separate | MEASURED-SOFTWARE | `test_security.py`; health counts; source panel shows check age vs content age |
| CAP identity is `(sender, identifier, sent)` and cross-sender cancellation is blocked | MEASURED-SOFTWARE | `test_security.py` regression cases |
| A stale or unverified CAP notice fails closed | MEASURED-SOFTWARE | `test_security.py`; no CAP signature validation, so not safety-critical |
| A verified upcoming (scheduled) warning stays visible in the brief | MEASURED-SOFTWARE | `test_prism.py::test_scheduled_alert_is_fresh_and_briefed` |
| TMD open data is release-cleared under Open Data Common G0 | MEASURED-SOFTWARE / LICENCE RECORD | `docs/source-verification-2026-12-05.md`; only `releaseCleared: true` sources |
| Media RSS feeds are lawful to redistribute | BLOCKED | No reuse licence recorded; public demo must not assume it |
| The classifier reaches macro-F1 0.6486 | AI-DIAGNOSTIC | 104 in-sample AI-labelled titles; thresholds tuned on the same set; not human, not held-out |
| The classifier reduces noise by 80% | NOT MEASURED | No human noise measurement exists; do not claim |
| PRISM saves 70% of reading time | NOT MEASURED | Harness exists, 0 participants; do not claim |
| Comprehension is noninferior or better | NOT MEASURED | 0 participants; harness only |
| The interface is accessible on mobile | MEASURED-SOFTWARE (partial) | `docs/accessibility-2026-12-06.md`: 390×844 browser run, no overflow, labels/alt/lang, keyboard budget selection, and declared color pairs pass WCAG AA. Not a screen-reader or WCAG audit |
| The study harness runs all four counterbalanced sequences | MEASURED-SOFTWARE | `research_study_test.py` with a synthetic fixture; not participant data |
| Real target users want continued use | NOT MEASURED | 0 non-team participants; no quotes or testimonials exist |
| The product is publicly deployed and judge-openable | BLOCKED | No public deployment; requires authorization and lawful sources |
| PRISM is fact-checked or verifies truth | NOT MEASURED / false framing | Headline-only grouping; no full-text verification |
| The system scales to 10,000 articles/day | NOT MEASURED | Pairwise grouping is O(n²); no scale test |

## Rules for future edits

1. Do not upgrade a status without a new stored artifact.
2. Keep AI-assisted labels labelled as AI-assisted, including sample size and
   in-sample threshold tuning.
3. Never turn a target ("70% time savings") into a result.
4. Never cite a participant count, quote or before/after that was not recorded.
5. When a number changes (for example a new ingestion), update the artifact date
   and the docs together; the live snapshot is mutable.
