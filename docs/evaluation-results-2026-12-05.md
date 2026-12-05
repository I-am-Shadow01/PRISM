# PRISM evaluation evidence — 2026-12-05

> Capture note: the live-snapshot counts in §3–4 (352→354 articles) are from the
> 15:02–15:03 UTC capture used for that replay. A later authorized ingestion
> produced 347 retained articles and 303 semantic events. The evaluation lock in
> §1 was created after that later ingestion; the stored baseline artifacts are
> unchanged.

Independent re-run of the offline evidence that exists in this repo. All numbers below were
recomputed in this session; nothing is quoted from prior docs without a stored artifact behind it.
No ingestion was run; `data/snapshot.json`, `data/events.json`, `data/baseline-*.json` and
`data/diagnostic-*.json` were read-only (SHA-256 of `baseline-events.json` and
`baseline-snapshot.json` unchanged before/after; `diagnostic.py` was run with its `DATA` redirected
to a temp directory, see §2).

## 1. Software checks

| Check | Command | Result |
|---|---|---|
| Evaluation unit tests | `python -m unittest -v test_evaluation` | 6 tests, OK (0.045 s) |
| Lock on frozen baseline | `python evaluation.py lock data/baseline-snapshot.json data/eval/2026-12-05-smoke-lock.json` | written; `lastDevelopmentDateICT` 2026-12-04, `earliestTestDateICT` 2026-12-08 |
| Freeze against live snapshot | `python evaluation.py freeze data/eval/2026-12-05-smoke-lock.json data/snapshot.json data/eval/2026-12-05-smoke-frozen.json` | exit 2: `Candidate snapshot predates lock or lacks updated timestamp` (snapshot 15:02:05Z, lock 15:03:30Z) |
| Freeze with an in-memory lock at 2026-12-05T00:00Z (no file written) | `evaluation.make_lock` + `evaluation.freeze` | refused: `No eligible held-out articles: {"developmentIdentity": 105, "beforeTestWindow": 249}` |
| Synthetic-fixture chain (software only) | `predict` → 3× `export` → `evaluate` on `data/eval/2026-12-05-smoke-synthetic-*.json` | freeze 4/4 eligible; predict wrote sealed predictions; export wrote 3 unsigned templates; `evaluate` exit 2: `Human reviewer/role attestation required`, no report file |

The synthetic cohort is 4 fabricated headlines used only to exercise the CLI plumbing; it is not
evidence and is not counted anywhere below. The real snapshots cannot currently produce an eligible
held-out cohort: every one of the 354 live articles is either a development identity (105) or older
than the 2026-12-08 ICT test window (249).

> The 2026-12-05 smoke lock in the table above is historical. After the final code change it was
> superseded by `data/eval/lock-2026-12-06.json`; that current lock's earliest eligible date is
> **2026-12-09 ICT**, one day before hand-in. No held-out human result is expected before submission.

## 2. AI-assisted development diagnostic (not human gold, in-sample)

Provenance: `data/baseline-events.json` (sha256 `cdf5eab2…`, 104 events) is the label source;
`data/diagnostic-labels.json` (104 labels: A 48, B 46, C 10; annotation string: *"Single AI
assistant, headline-only, development diagnostic; not human ground truth."*). Reproduced with
`python diagnostic.py` after `diagnostic.DATA = <tempdir>` and copying only
`baseline-events.json` into it, so the stored report was not overwritten. Output matched
`data/diagnostic-report.json` field-for-field except wall-clock encoding time (1.414 s).

| Method | macro-F1 | A P / R | B P / R | C P / R | A→C suppression |
|---|---|---|---|---|---|
| Lexical (`classify`) | 0.3321 | 0.8333 / 0.1042 | 0.4639 / 0.9783 | 1.0000 / 0.1000 | 0/48 |
| Semantic raw (`tier_from_scores` on prototype sims) | 0.5739 | 0.7660 / 0.7500 | 0.7600 / 0.4130 | 0.2812 / 0.9000 | 6/48 (0.125) |
| Semantic gated (shipped thresholds) | 0.6486 | 0.6393 / 0.8125 | 0.7179 / 0.6087 | 1.0000 / 0.4000 | 0/48 |

Predicted tier counts: lexical A 6 / B 97 / C 1; semantic raw A 47 / B 25 / C 32; gated A 61 / B 39 / C 4.
Clustering diagnostic: 11 hand-picked "known" same-event pairs, 7 detected at `MERGE_THRESHOLD`,
0 other pairs detected. That is a pair spot-check, **not** clustering precision/recall/F1, because
the other ~5,400 pairs were never annotated.

Why this is weak evidence: one annotator (an AI assistant), headline-only, B assigned by default to
everything unlisted, and `NOISE_MARGIN`/gating were tuned on these same 104 examples. The 0.6486 is
an in-sample development number; the 6 A→C cases that raw scoring produced are exactly what the gate
now hides, so the gated A→C of 0 is partly a property of the tuning, not an independent measurement.
Labels attach to the 104 event representatives, not all 105 articles.

## 3. Clustering replay on the frozen baseline (same data, two methods)

`data/baseline-snapshot.json` (sha256 `ce762f6a…`, `updated` 2026-12-04T16:04:04Z) replayed through
the `evaluation.predict` path (`engine.build` with `DATA` patched to a temp dir and the capture clock
frozen, plus `prism.cluster`), then compared with the stored `baseline-events.json`.

| Artifact | Events | Tiers A/B/C | Multi-source events | Article coverage |
|---|---|---|---|---|
| Stored `baseline-events.json` (legacy schema) | 104 | 6 / 97 / 1 | 1 (size 2) | 105/105 |
| Semantic replay (current engine) | 99 | 60 / 33 / 6 | 6 (max size 2) | 105/105 |
| Lexical replay (`cluster`) | 104 | 6 / 97 / 1 | 1 (size 2) | 105/105 |

The lexical grouping matches the stored event grouping exactly (same 104 source-sets); the semantic
grouping does not.
The stored file also lacks `fresh`, `costSeconds`, `categories` and `related`, fixes `minutes` at 1,
and its tier histogram matches the diagnostic lexical predictions exactly — i.e. it is an older,
lexical-only generation, not output of the current engine. Semantic inference used a fresh temp
cache (137 misses, 0 hits); no live cache or event file was read for grouping.

The 112-semantic / 117-lexical figures in `docs/evaluation-protocol.md` correspond to a 120-article
snapshot that is **not stored anywhere in the repo**; the live snapshot was overwritten by ingestion
and grew from 352 to 354 articles during this session. Those two numbers are therefore not
reproducible today and should not be cited without the missing snapshot.

## 4. Snapshot facts (frozen baseline, recomputed)

- 105 articles, 105 unique IDs, 105 unique canonical URLs, 0 missing `published`.
- Publishers present: matichon 50, khaosod 50, thailand.go.th 5. Capture status: prachatai and isra
  returned 0 items (`ok: false`) — 3 of 5 attempted sources produced data in this artifact.
- Publication dates (Asia/Bangkok): 100 on 2026-12-04, plus 2026-09-08 (1), 2025-09-01 (1),
  2025-08-07 (3); range 2025-08-07 → 2026-12-04.
- Tier distribution of the stored events: A 6, B 97, C 1; 103 singletons + 1 pair.
- Live `data/snapshot.json` is **mutable** (a running server rewrites it); it is not a citable artifact.

## 5. What is NOT measured

No human gold labels, no held-out cohort, no reviewer agreement (kappa), no pairwise clustering
precision/recall/F1 against real events, no NDCG, no equal-attention-budget comparison, no
comprehension/time/cognitive-load study, no real participants (0), no citation/claim accuracy
(checking full text was never done — headlines only), no latency percentiles or cost measurement.
The unit-test fixtures and the synthetic CLI chain are software checks only.

## 6. What a real held-out human evaluation still needs

1. Final code freeze and a development snapshot that is the union of *every* examined snapshot
   (the 105-article baseline alone is insufficient; the live state must be captured to a stable
   file first). The current lock is `data/eval/lock-2026-12-06.json`.
2. A candidate capture on/after 2026-12-09 ICT (two complete intervening Bangkok days after the
   6 Dec lock), retained whole — the live snapshot must stop being overwritten, or eligible
   articles are lost. Do not inspect titles before `freeze`/`predict`.
3. Two independent Thai-speaking reviewers plus a separate adjudicator, blind to model output and
   to each other, `human: true`, 100 % row coverage, `U`/`null` for unresolved items.
4. Adjudication of same-event overlap with development headlines, excluding whole leaked events.
5. One scoring pass with no retuning afterwards, archiving lock, frozen cohort, predictions,
   all three annotation files and the report.
6. Separately, human tier labels for the existing 104 diagnostic items, to test whether the AI
   labels themselves are valid before any 0.6486-style number is quoted externally.
7. Suggested (not measured) minimum: ≥150 adjudicated articles so that the ~10 % C stratum yields
   ~15 C items; below that, per-class F1 is dominated by a handful of rows.
