# Security and reliability audit — 2026-12-04

Scope: private local prototype, baseline HEAD `91c9722`. Reviewed `prism.py`,
`engine.py`, `semantic.py`, `serve.py`, source registry and web rendering. All
reproductions use synthetic fixtures, temporary directories and mocked network
access. No production changes, server requests, refresh or shared data writes.
This is not a comprehensive penetration test or certification.

## Fix status — 2026-12-05

All six reproduced defects are fixed and their regression tests now pass
(`python -m unittest -v test_security`: 6/6 OK; full suite 37/37 OK on 2026-12-06). Verified fixes:

| Defect | Fix |
|---|---|
| CAP Cancel without `info` returned unknown | Envelope fields (sender, identifier, sent, status, msgType, references) are parsed before `info`; a valid Actual Cancel is terminal even without `info`. |
| Identifier-only CAP identity | Identity is `(sender, identifier, sent)` with normalized time; ingestion and clustering share `cap_key`/`alert_key`/`reference_key`. A different sender cannot cancel another sender's notice. |
| Scheduled notice never activated at serve | `current_data` derives active/scheduled/expired from validated status, effective/expiry and a fresh check; verified scheduled notices activate, stale ones fail closed to unknown, and a verified upcoming notice is treated as fresh and kept in the brief. |
| 48 h-old check marked recent | Source status separates connectivity, check age (30 min), content age (72 h) and availability: `recent`, `stale`, `unverified`, `unavailable`. |
| Shared `.tmp` path for concurrent writes | `write_json` uses a unique `mkstemp` file in the target directory, flush/fsync, atomic replace, cleanup and a bounded Windows sharing-violation retry. |
| Corrupt cache BLOB crashed encoding | Cached vectors are length/type/finite/norm validated; invalid rows are treated as misses and replaced. The cache is bounded to 50,000 rows. |

Additional hardening in the same pass: CAP namespace/root validation, required
identity and expiry for Alert/Update, expiry-after-effective ordering, terminal
Cancel preservation on failed fetch, bounded CAP child requests, 7-day ordinary
retention with per-source caps, retained-vs-fetched source counts, `/api/feed`
single-generation reads, corrupt-snapshot 503 handling, health freshness count,
UI CAP-state/revision fingerprints and periodic visible refresh.

Follow-up on 2026-12-06: `--refresh-minutes` now runs both ingest and semantic
build (ingest alone left the served `events.json` stale forever); a browser
refresh failure keeps the last rendered feed and prints "อัปเดตไม่สำเร็จ" instead
of blanking it. Regression coverage: `test_invariants.py::test_refresh_rebuilds_events_after_ingest`
and the refresh-failure step in `demo_test.py`.

Residual risks from the list below remain: no CAP signature validation, no
cross-process ingestion transaction, no server-side generation ID, and no
independent penetration test. The six regression cases are evidence of fixed
specific behaviours, not proof of production security.


## Reproduced defects (baseline evidence)

Run `python -m unittest -v test_security`. At baseline HEAD `91c9722`: 6 tests, 5 failures and
1 error in 0.038 seconds (Windows, local Python). These were regression tests for
desired behavior; a failing baseline was intentional evidence, not a pass. The
fix-status table above records the current result.

| Priority | Defect and observed result | Recommended fix |
|---|---|---|
| High | `prism.py:72–99`: Actual Cancel without optional `info` returns unknown before extracting message type, sender and references. Test observes `None` instead of `Cancel`. | Parse and validate the CAP envelope independently of `info`; accept valid public cancellation references without requiring info. Do not mark unknown envelopes active. |
| High | `prism.py:179–190`, `engine.py:108–126`: identity is reduced to identifier alone. Synthetic cancellation referencing sender B with same identifier as sender A incorrectly makes A inactive. | Key CAP identity and references by `(sender, identifier, sent)` using normalized timestamps. Use same identity helper for ingestion and clustering. Validate actual public update/cancel metadata, reject malformed references. |
| Medium | `serve.py:24–38`: scheduled notice does not transition after its effective time, even with a two-minute-old verified check; test remains `scheduled`. | Derive active state from time, validated status, effective/expiry and freshness; keep cancellation/supersession sticky. Recalculate score/tier consistently. |
| Medium | `serve.py:21–23`: source check 48h ago with publication 49h ago still marked `recent`. This conflates recent content with current connectivity in UI. | Distinguish content recency, check age and latest success; use explicitly documented freshness threshold for checks (e.g. 30 min with 15 min refresh). |
| Medium | `prism.py:132–136`: overlapping writers use one `.tmp` file; synchronized replaces observe just one distinct temp path for two writes. Even if both calls return successfully on a particular filesystem, isolation is absent. | Unique temp path in same directory, flush then atomic replace, cleanup; serialize the complete ingestion/build transaction across CLI and refresh processes to avoid stale overwrites. |
| Medium | `engine.py:46–52`: a six-byte cached BLOB raises `ValueError: buffer size must be a multiple of element size`. | Validate BLOB type/length before decoding; validate finite, near-unit norm; treat invalid rows as misses and replace with fresh validated vectors. |

## Additional code-review findings (not independently reproduced)

- **CAP trust and lifecycle:** `cap_alert` accepts non-CAP XML root/namespace,
  lacks scope and sender validation, and defaults effective time to sent. A
  notice with missing sent/effective/expiry or invalid ordering should remain
  unknown. Choose language without discarding other applicable info blocks;
  overlapping geographic info, onset and expiry can differ. HTTPS and an
  exact path restriction do not constitute independent signature verification.
- **CAP stale records:** a failed fetch overwrites even terminal states with
  unknown, then expiry overrides them. A replaced record at the same URL can
  lose identity/reference metadata; an old cancellation that is pruned or
  overwritten can disappear. Preserve validated terminal references and audit
  provenance independently of current feed presence; never infer a notice is
  currently active from stale cached data. If a scheduled notice cannot be
  freshly verified, use unknown rather than activating it.
- **Refresh:** the 12-second urllib socket timeout is not a total wall-clock
  download budget; CAP child requests are serial within a feed, up to 100.
  Outer refresh subprocess timeout is 180 s; snapshot and events are separate
  publication steps. Failed build can leave a newer ingestion snapshot and
  older event snapshot. Add deadline/capped child fetch concurrency, generation
  identifiers, coherent commit and explicit refresh failure diagnostics.
- **Source and storage growth:** seven-day retention only prunes old published
  items not observed this fetch. Undated records are never pruned; repeatedly
  returned old records survive. SQLite cache is unbounded across runs; pairwise
  semantic matrix uses quadratic memory and time. Bound source working sets
  by age/last-seen/count; retain valid long-lived CAP separately; prune cache by
  last access, test worst-case size. Preserve source status even when all items
  are old. Ordinary recent cached headlines can remain useful while disconnected,
  but UI must disclose their source check age.
- **URL safety:** `safe_url` allows arbitrary HTTP(S) hosts, ports and links to
  local addresses (only displayed, not fetched). Registry endpoints are
  operator-controlled, CAP child URLs are allowlisted, redirects are refused;
  no evidence of an arbitrary user-controlled server-side request path. Do
  not extend fetch to arbitrary article URLs without explicit host/address and
  redirect policy. Canonicalization currently strips trailing slash and rewrites
  query encoding, potentially merging distinct or signed URLs; keep original
  click URL and use a separate conservative dedup key.
- **Serving/UI:** corrupt or missing schema in events JSON can cause unhandled
  exceptions; health reports ready if any event exists, regardless of age.
  `/api/events` and `/api/brief` are independent reads, so they may return
  different generations during refresh. UI timer only reloads on existing
  active alert expiry, not ordinary changes or scheduled transitions. Delta
  fingerprint excludes CAP state and reference changes; same-title update may
  go unnoticed. Use generation-consistent API and periodic visibility-aware
  refresh; include significant CAP revision fields in delta fingerprint.
- **Positive controls:** loopback bind, no redirects, bounded XML bytes with
  DTD/entity/NUL rejection, explicit CAP host/path, local pinned model with no
  token, parameterized SQLite, textContent for external titles and links with
  HTTP(S)/noopener/noreferrer, JSON no-store/nosniff, CSP. These are useful
  prototype controls, not proof of production readiness. Keep current private
  release policy and public safety disclaimer.

## Acceptance criteria

All six regression tests pass along with existing tests; CAP identity is
consistent through ingestion/clustering; active notices fail closed under
missing, malformed, stale or superseded data; source availability and content
age are separately visible; concurrent ingestion cannot publish stale or
partial generations; corrupted cache does not prevent rebuilding. Verify UI
generation and alert lifecycle with isolated fixtures before considering live
deployment. No external validation was performed by this audit.
