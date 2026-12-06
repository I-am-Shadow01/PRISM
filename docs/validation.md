# Development evidence — updated 2026-12-05

This file records what was actually measured locally. It is not a human study,
not an independent held-out benchmark and not a claim of production accuracy.
Older figures that cannot be reproduced from a stored artifact are marked as
historical rather than repeated as current evidence.

## Live local run (2026-12-05 22:16 ICT)

`python prism.py ingest` against the configured feeds produced:

- 453 retained metadata records from 10 configured sources; 9 sources connected
  (Isra returns no usable items).
- 395 semantic events: A 238 / B 148 / C 9; 43 events contain more than one source.
- 5 source families have at least one retained article: Matichon, Khaosod,
  Prachatai, TMD CAP (private research only) and TMD open-data daily forecast.
- Isra returned an empty RSS channel; Thailand.go.th returned only stale
  September items and none survived the 7-day working window.
- TMD open-data warning API connected successfully but had no active warning
  records at capture time. This is a valid empty result, not a fetch failure.
- 0 retained records had a missing publication date.
- Warm semantic build: 3.330 s median / 3.490 s p95 in the latest batch
  (3.33–3.97 s median across three batches); lexical: 3.332 s median.
  A 5-minute brief computed in 0.011–0.016 s. See `docs/benchmark-2026-12-05.md`.
- RSS success is not source reliability and is not a reuse licence. In this
  private registry, the TMD open-data API is the only release-cleared source;
  the media feeds and TMD CAP RSS are not release-cleared. The separate demo
  registry adds CC BY-SA 4.0 Wikipedia timelines. See
  `docs/source-verification-2026-12-05.md` and `docs/demo-release-cleared.md`.

## Tests and browser checks

- `python -m unittest` — 43 tests, OK (2026-12-06). This includes the six
  previously red security/reliability regressions, the randomized knapsack
  comparison against exhaustive search, CAP identity/reference cases, TMD
  open-data adapter cases, the verified-scheduled-alert briefing case, retry and
  tier-cap cases, and new invariant tests for budgets (1,000 randomized checks),
  clustering partition (50 randomized trials), link safety, demo licensing,
  Wikipedia parsing and outage freshness. Evidence classes and unproven
  assumptions: `docs/invariants.md`.
- `python demo_test.py` — release-cleared demo: 18 records → 16 events, all six
  sources licence-labelled, 3-minute brief = 4 events / 180 s, first cited
  original resolved HTTP 200, grouped event with 2 reports, gzip static/API
  round-trip, slow load, refresh failure, and a browser-visible total-outage
  state with real check age for all eight sources. Synthetic browser run, not
  participant data. Reports: `data-demo/evidence/demo-test.json` and
  `docs/evidence/demo-test-2026-12-06.json`.
- `python source_health.py --runs 3` — 8 feeds × 3 runs = 23/24 successful
  checks; TMD warnings and USGS were connected but empty on this run. This is
  connectivity/parser success, not content quality or a guarantee for other
  networks. Report: `docs/evidence/source-health-2026-12-06.json`.
- `python mobile_timing.py --runs 3` — same 303-event snapshot at 400 kbps /
  400 ms CDP emulation: 589,386 → 73,680 wire bytes (8.0×); median first card
  13,679 → 3,375 ms (4.05×). The demo snapshot improved 3,400 → 1,841 ms (1.85×)
  after static text assets were gzipped too.
  Full record and caveats: `docs/mobile-timing-2026-12-06.md`.
- `python browser_test.py` — Playwright with installed Chrome passed desktop
  1440×900 and mobile 390×844 against 303 real events: API health, four budgets,
  C/all/delta tabs, evidence links, search, read-to-delta, consent and two study
  rounds. Accessibility assertions also pass: Thai document language, one `h1`,
  accessible names on buttons/links, labels on fields, `alt` on images, no page
  errors and no horizontal overflow. Keyboard focus + Enter changes the budget.
  This is a smoke check, not a screen-reader or WCAG audit. The bounded
  accessibility record is `docs/accessibility-2026-12-06.md`; all declared color
  pairs pass WCAG AA.
- Screenshots and `data/evidence/browser-test.json` are local, private artifacts.
  Automated study interactions are not participant data.

## AI-assisted diagnostic (not human gold, in-sample)

Frozen `data/baseline-events.json` (104 event representatives) with labels from
one AI assistant: A 48 / B 46 / C 10. Thresholds were selected on these same
examples. The stored baseline is a legacy lexical generation, not current-engine
output.

| Method | Macro-F1 | A recall | C recall | A wrongly C |
|---|---:|---:|---:|---:|
| Character n-gram | 0.3321 | 10.42% | 10% | 0/48 |
| E5 raw | 0.5739 | 75% | 90% | 6/48 |
| E5 margin 0.035 | 0.6486 | 81.25% | 40% | 0/48 |

C precision 4/4 is an unstable estimate. Never report these as human-annotated,
held-out, production accuracy, 80% noise reduction, or zero real-world risk.
The pair spot-check (7 of 11 hand-picked likely-equivalent pairs detected, zero
other pairs detected) is not clustering precision/recall/F1 because the other
pairs were never annotated.

## Corrections to earlier notes

- The earlier "120 articles / 112 semantic / 117 lexical" figures came from a
  120-article snapshot that is not stored anywhere in the repository. They are
  not reproducible today and must not be cited as current evidence.
- The stored baseline snapshot has 105 articles and 104 stored events; its
  grouping matches the lexical baseline exactly. Replaying the current semantic
  engine on it gives 99 events (A 60 / B 33 / C 6).
- The live `data/snapshot.json` is mutable and is not a citable frozen artifact.
  A development-union snapshot was created on 2026-12-05:
  `data/eval/development-union-2026-12-05.json`. The prospective lock was
  regenerated on 2026-12-06 after the final code change:
  `data/eval/lock-2026-12-06.json` (352 development articles, earliest eligible
  test date **2026-12-09 ICT**). The earlier `lock-2026-12-05.json` is
  superseded because its code fingerprint no longer matches. Changing the
  covered source files again requires another lock.
- Because the freeze is dated 2026-12-06, a date-disjoint held-out cohort cannot
  exist before 2026-12-09, one day before hand-in. A completed human evaluation
  is therefore **not expected before submission**; the lock exists for honest
  post-deadline work, and no held-out result is claimed.

## Not measured

No human gold labels, held-out human evaluation, reviewer agreement, pairwise
clustering F1, human-judged NDCG, comprehension/time/cognitive-load study, real
participants (0), full-text claim accuracy, or public deployment. CAP notices
use original sent/expiry/area fields and explicit reference chains, but there is
no independent CAP signature validation. Do not rely on this prototype for
safety decisions.
