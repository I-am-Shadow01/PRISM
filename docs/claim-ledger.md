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
| The brief respects the selected budget | MEASURED-SOFTWARE | `browser_test.py` asserts summed cost ≤ 3/5/10/15 min; `test_invariants.py` adds 1,000 randomized budget checks (200 sets × 5 budgets) and 100 knapsack-vs-exhaustive comparisons; 43/43 tests pass. Evidence classes: `docs/invariants.md` |
| Grouping is explainable and shows sources | MEASURED-SOFTWARE | Browser E2E opens evidence panel and original links; UI shows reason text; `test_invariants.py` checks `cluster()` partitions every input article exactly once across 50 randomized trials; quality is not proven |
| Source links are http(s) and citations are reachable | MEASURED-SOFTWARE | `test_invariants.py` rejects javascript/data/file/userinfo URLs; `demo_test.py` resolves the first cited original (HTTP 200) |
| Low-value items are de-prioritised, not censored | MEASURED-SOFTWARE | C tab reachable in browser test and matches full C count; C excluded only from brief |
| Freshness and source-check age are separate | MEASURED-SOFTWARE | `test_security.py`; health counts; source panel shows check age vs content age; `test_invariants.py` covers outage and old-content cases |
| CAP identity is `(sender, identifier, sent)` and cross-sender cancellation is blocked | MEASURED-SOFTWARE | `test_security.py` regression cases |
| A stale or unverified CAP notice fails closed | MEASURED-SOFTWARE | `test_security.py`; no CAP signature validation, so not safety-critical |
| A verified upcoming (scheduled) warning stays visible in the brief | MEASURED-SOFTWARE | `test_prism.py::test_scheduled_alert_is_fresh_and_briefed` |
| TMD open data is release-cleared under Open Data Common G0 | MEASURED-SOFTWARE / LICENCE RECORD | `docs/source-verification-2026-12-05.md`; only `releaseCleared: true` sources. The demo adds `DailySeismicEvent` under the same G0 dataset licence. |
| USGS earthquake metadata is public domain | LICENCE RECORD | USGS copyrights-and-credits page: most USGS information is U.S. public domain; non-USGS material excluded. Demo uses metadata and links only; no USGS endorsement implied. |
| A release-cleared demo runs end-to-end without media RSS | MEASURED-SOFTWARE / LICENCE RECORD | `sources.demo.json`, `docs/demo-release-cleared.md`, `demo_test.py`: Thai/English Wikipedia timelines (CC BY-SA 4.0) + TMD open data (G0) + USGS earthquake API (public domain); 18 records → 16 events; 3-min brief = 4 events / 180 s; 6/6 sources licence-labelled |
| Regional seismic metadata cannot displace a Thai public-interest story in the brief | MEASURED-SOFTWARE | `prism.capped_tier` + `engine.py`: seismic items carry `tierCap: "B"`; active official CAP alerts are never capped; `test_invariants.py::TierCapInvariants`; current 3-minute brief contains 4 non-seismic events / 180 s |
| Transient source failures are retried and rates are visible | MEASURED-SOFTWARE | `prism.bounded_get` retries 408/425/429/5xx/network up to 3 attempts with bounded backoff and `Retry-After`; per-host pacing; `test_invariants.py::RetryInvariants`; `source_health.py` recorded 18/18 successful checks across 6 sources × 3 runs on 2026-12-06. Connectivity success is not content quality or a guarantee for other networks |
| Wikipedia reuse is attributed, licence-linked and revision-pinned | MEASURED-SOFTWARE / LICENCE RECORD | Wikimedia Terms of Use (CC BY-SA 4.0); UI shows licence, change notice and `oldid` permalink; cited originals linked separately |
| Gzip reduces the mobile API bottleneck | MEASURED-SOFTWARE | `docs/mobile-timing-2026-12-06.md`: 589,386 → 73,680 bytes (8.0×); median first card 13,679 → 3,375 ms (4.05×) at 400 kbps/400 ms CDP emulation on the same 303-event snapshot |
| The demo remains readable when all sources are down | MEASURED-SOFTWARE | `demo_test.py` + `test_invariants.py`: cached events still served; every source marked unavailable; the mobile UI shows "ไม่พร้อมใช้งาน" and the real check age while cards stay visible; the card `fresh` flag remains publication-age only and is displayed separately from source verification; CAP alert states fail closed |
| A failed UI refresh keeps the last readable feed | MEASURED-SOFTWARE | `web/app.js` + `demo_test.py`: aborted `/api/feed` leaves cards intact and shows "อัปเดตไม่สำเร็จ"; not a substitute for source verification |
| The refresh worker updates the served events, not only the snapshot | MEASURED-SOFTWARE | `serve.refresh_once` runs ingest then build; regression `test_invariants.py::test_refresh_rebuilds_events_after_ingest` |
| A 100× mobile speed-up was achieved | NOT MEASURED / not claimed | Measured 4.05× time and 8× API bytes; static text 2.9×; remaining time is RTT/render, not compressible payload |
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
