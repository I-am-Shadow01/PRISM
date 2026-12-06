# Invariants and evidence classes — 2026-12-06

This file separates what is **argued from the implementation**, what is
**exhaustively checked on sampled inputs**, what is a **specific regression**,
and what is **not proven**. Randomized tests are evidence over the sampled
inputs, not a proof for every possible input. No formal verification was done.

Reproduce: `python -m unittest -v test_invariants test_security`; live source
checks: `python source_health.py --runs 3`.

## 1. Budget invariant

**Statement:** `prism.brief(events, minutes)` returns a subset of the input
events whose estimated `costSeconds` sum is ≤ `minutes × 60`; selected events
are fresh and not tier C; no event appears twice.

**Evidence class: ARGUED + RANDOMIZED.**
- The 0/1 knapsack DP only builds `dp[b]` from `dp[b-cost]` with `b ≤ budget`,
  so a reachable state cannot exceed capacity. This is a code-level argument,
  not a formal proof.
- `test_budget_never_exceeded_and_only_eligible_events`: 200 seeded random
  event sets (0–18 events, costs 1–400 s, scores 0–120) × 5 budgets
  (1/3/5/10/15 min) = **1,000 checks**. All pass.
- Assumption: costs are non-negative integers. `brief` clamps a missing/zero
  cost to at least 1 s, but a negative cost is not a supported input. The
  production engine emits 30–75 s, so this assumption holds for the app.

**Optimality:** `test_knapsack_matches_exhaustive_on_random_small_sets` compares
the DP score with exhaustive enumeration of every subset on **100** random sets
of 0–9 events (budgets 60/120/180/240 s). All scores match. This samples the
optimality claim; it is not a proof for arbitrary sizes.

## 2. Grouping invariant

**Statement:** `prism.cluster(articles)` partitions the input: every article
appears in exactly one event, no article is dropped or duplicated, event IDs are
unique, and every event has at least one source.

**Evidence class: ARGUED + RANDOMIZED.**
- By construction, each article is processed once and is either appended to one
  existing group or starts one new group; each group becomes one event.
- `test_cluster_is_a_partition_and_keeps_ids_unique`: **50** seeded trials,
  0–40 articles each, six phrase families, publication dates spanning 1–10 Dec
  2026 (including gaps over the 48 h merge gate). All pass.
- Assumption: input article IDs are unique. Ingestion derives them from a
  SHA-256 identity hash; duplicate IDs are not expected, and the test uses
  unique IDs.

**Not proven:** grouping quality, semantic correctness, cross-language merging,
or that complete-link at threshold 0.72 is the right trade-off. The Thai and
English reports of one event did not merge; that is a known limitation, not a
passed invariant.

## 3. Source-link invariant

**Statement:** externally displayed links are `http`/`https`, have a host, and
carry no username/password; `javascript:`, `data:`, `file:`, `ftp:`, hostless
and userinfo URLs are rejected.

**Evidence class: EXAMPLE-BASED (not exhaustive).**
- `test_safe_url_rejects_active_or_ambiguous_schemes`: 8 bad examples and 2 good
  examples; all pass.
- `test_references_keep_only_external_http_links` checks the Wikipedia citation
  parser drops wiki-internal links.
- **Not an SSRF guard.** `safe_url` allows loopback/private hosts and unusual
  ports. The product only renders these links and does not fetch arbitrary
  article URLs server-side. Do not reuse `safe_url` as a server-side fetch
  allowlist.
- `canonical()` strips `utm_*`, `fbclid`, `gclid`, fragments and a trailing
  slash; this can merge distinct or signed URLs. It is a dedup key, not a
  security boundary. The audit flags this; keep the original click URL.

## 4. Freshness and verification invariant

**Statement:** connectivity, check age and content age are separate signals; a
cached event remains readable during an outage but its source is marked
unavailable and its real check age is shown; a recent check does not make old
content fresh; an empty source with an old check is unverified.

**Evidence class: REGRESSION + E2E.**
- `test_empty_source_with_old_check_is_unverified_not_recent`
- `test_cached_events_survive_source_outage_with_age_visible`
- `test_recent_check_but_old_content_is_stale`
- `demo_test.py` browser outage step: all 6 demo sources show “ไม่พร้อมใช้งาน”
  and “ตรวจล่าสุด …”, header shows 0/6, cards remain visible.
- Policy choices (30-minute check limit, 72 h ordinary window, 168 h for
  day-precision Wikipedia rows) are product decisions, not measured truths.

## 5. CAP alert lifecycle

**Statement:** CAP identity is `(sender, identifier, sent)`; a valid Actual
Cancel is terminal even without `info`; another sender cannot cancel a notice; a
scheduled notice activates only after its effective time when freshly verified;
stale, malformed or unverified notices fail closed to unknown/expired.

**Evidence class: REGRESSION (specific cases).**
- `test_security.py` 6/6: cancel without info, cross-sender cancellation,
  scheduled activation, 48 h-old check, concurrent temp paths, corrupt cache.
- Additional hardening is documented in `docs/security-audit.md`.
- **Not proven:** no CAP XML signature validation and no comprehensive
  malformed-envelope fuzzing. This is not a safety-critical warning system.

## 6. Release-cleared demo registry

**Statement:** every source served by `--demo` is marked `releaseCleared`,
carries a licence and an HTTPS licence URL, and uses only the allowlisted
adapters.

**Evidence class: DATA INVARIANT + EXTERNAL LICENCE RECORD.**
- `test_demo_registry_is_release_cleared_and_licensed` checks all 6 entries and
  the allowlisted methods (`WIKIPEDIA-TIMELINE`, `TMD-OPEN-DATA`,
  `USGS-EARTHQUAKE`).
- `demo_test.py` checks every served source is licence-labelled at runtime.
- The underlying terms are external facts recorded in
  `docs/source-verification-2026-12-05.md` and `docs/demo-release-cleared.md`;
  they can change. This is not legal advice.

## 7. Demo E2E behaviour

**Statement:** on the current release-cleared snapshot, a mobile browser can set
a 3-minute budget, see 4 cards totalling 180 s, open provenance, follow a cited
original (HTTP 200), switch views, mark read, and keep reading during a total
source outage.

**Evidence class: E2E on one dataset and one machine.**
- `demo_test.py`: 26 records → 17 events, 4 cards / 180 s, citation HTTP 200,
  grouped event with 2 reports, gzip round-trip, slow load, refresh failure,
  outage UI for 8 sources.
- `browser_test.py`: desktop 1440×900 and mobile 390×844, 0 page errors.
- Not proof for other devices, browsers, networks or datasets, and not human
  evidence.

## 8. Tier cap

**Statement:** a source can declare `tierCap` so its items cannot be promoted
above that tier; an active official alert is never capped.

**Evidence class: ARGUED + REGRESSION.**
- `prism.capped_tier` only downgrades (`A`→`B`, `B`→`C`), never upgrades, and
  returns the original tier when `is_active=True`.
- `test_invariants.py::TierCapInvariants` covers downgrade, no-upgrade, active
  alert exemption and no-cap cases.
- Current use: TMD and USGS seismic metadata carry `tierCap: "B"` so minor
  regional earthquakes do not enter the 3-minute brief. This is a product policy,
  not a claim that those earthquakes are unimportant or that tier B is correct
  for every reader.

## 9. Source retry and health

**Statement:** transient HTTP/network failures are retried with bounded backoff;
permanent 4xx are not; per-host request starts are paced; source status exposes
accumulated success rate.

**Evidence class: REGRESSION + LIVE MEASUREMENT.**
- `test_invariants.py::RetryInvariants` checks a 429 is retried once and a 404 is
  not retried.
- `source_health.py --runs 3` on 2026-12-06: 8 feeds × 3 runs = **23/24
  successful checks**. Two feeds are legitimately empty (TMD warnings, USGS) and
  EMSC returned upstream HTTP 502 on one run. Artifact:
  `docs/evidence/source-health-2026-12-06.json`.
- **Not proven:** success on other networks, future source changes, content
  freshness, or that a 200 response is truthful. Retry does not fix a wrong
  payload.

## 10. What is not proven

- No formal verification or exhaustive search over real data.
- No held-out human evaluation, comprehension or time-saving result (0
  participants; 0 human labels).
- No scale proof: pairwise grouping is quadratic; 395 events is the tested size.
- No CAP signature validation or production security certification.
- No guarantee that external sources remain live, unchanged or lawfully
  reusable; demo licensing is a recorded snapshot, not a perpetual grant.
- No guarantee that the same ranking is correct for every reader; costs and
  weights are provisional.

## 11. Counterexample search performed

We looked for: budget overflow, duplicate selected IDs, dropped/duplicated
articles, non-partition groups, accepted active schemes, userinfo URLs,
cross-sender cancellation, stale alerts marked active, and cached events
disappearing during outage. None was found in the tests above. A found
counterexample would be added here and fixed with a regression test.

## 12. Historical defects → regression tests

These were reproduced before being fixed (see `docs/security-audit.md`). Each
row is a specific regression, not a universal proof.

| Historical defect | Regression test |
|---|---|
| CAP Cancel without `info` lost the cancellation | `test_security.py::test_cancel_without_info_preserves_reference` |
| Identifier-only CAP identity allowed cross-sender cancellation | `test_security.py::test_cancel_does_not_supersede_different_sender` |
| Scheduled notice never activated after its effective time | `test_security.py::test_scheduled_alert_activates_while_verified` |
| A 48 h-old check was reported as recent | `test_security.py::test_source_success_does_not_imply_recent_check`; `test_invariants.py::test_recent_check_but_old_content_is_stale` |
| Concurrent writers shared one `.tmp` path | `test_security.py::test_concurrent_json_writes_do_not_share_temporary_path` |
| Corrupt cache BLOB crashed encoding | `test_security.py::test_bad_cache_blob_recomputed` |
| `--refresh-minutes` ingested but never rebuilt served events | `test_invariants.py::test_refresh_rebuilds_events_after_ingest` |
| A failed UI refresh erased the readable feed | `demo_test.py` refresh-failure browser step |
| Static assets were sent uncompressed | `demo_test.py` `staticAssets` round-trip step |
| A total outage did not show source age in the UI | `demo_test.py` outage browser step (`outageUi`) |

