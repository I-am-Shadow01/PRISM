# PRISM — Thailand Intelligence

Hackathon research prototype, Aether track. Deadline 2026-12-10 18:00 ICT.
Python 3.11, local quantized multilingual E5 embeddings, no paid inference or API keys.

**Public demo (release-cleared sources only): https://i-am-shadow01.github.io/PRISM/**

Short-domain mirror, same files: https://prism-khaki-three.vercel.app/

The GitHub Pages link is the canonical one. It is a dated snapshot of a real
ingestion run, republished by GitHub Actions every morning at 21:00 UTC
(04:00 ICT) and on demand. Every run fetches the eight cleared feeds live;
nothing on the page is a hand-made fixture. The page states which snapshot it
is. The local server below is the live-refresh path used for recording.

The Vercel mirror is refreshed by hand, so it can lag behind Pages; it is there
for a URL that is easier to read out loud. See `docs/live-demo.md` for how it is
redeployed and what has broken on it before.

```
python -m pip install -r requirements.txt
python semantic.py --download
python -m unittest -v
python prism.py ingest
python serve.py
```

Open http://127.0.0.1:8769/. Snapshot and generated events are ignored by Git.
RSS/open-data metadata only: no full article storage, no automatic fact-checking or
generated summaries. Reading costs are provisional estimates (30–75 seconds
per card); they exclude reading linked articles. A/B/C uses similarity to
synthetic examples with a conservative margin before suppressing C. C is
hidden only in briefing and is always available in the full interface.
Event clustering combines multilingual embeddings and character n-grams
with complete-link and a 48-hour gate. Related suggestions are distinct
from merged events. Neither classification nor clustering verifies facts.

Source status separates connectivity, check age and content age. CAP notices use
sender/identifier/sent identity, effective/expiry checks and explicit reference
chains; a stale or unverified notice fails closed. The release-cleared path uses
TMD open data (`data.tmd.go.th`, Open Data Common G0), Thai/English Wikipedia
timelines (CC BY-SA 4.0, revision-pinned, with cited original links) and the USGS
earthquake API (public domain). Media RSS feeds and TMD CAP RSS are **not**
release-cleared, so a public general-news demo is blocked until their terms are
resolved. See `docs/source-verification-2026-12-05.md` and
`docs/demo-release-cleared.md`. Do not rely on this prototype for safety decisions.

Release-cleared demo (separate data directory; private research data untouched):

```
python prism.py ingest --demo
python prism.py build --demo
python serve.py --demo --refresh-minutes 15
```

`--refresh-minutes 15` is the minimum and is what makes the demo live: a background
worker re-runs ingest and build every 15 minutes, and every request re-derives
alert state, freshness and ordering from the stored timestamps. Without the flag the
server serves the snapshot as-is. Ingestion itself is always live - every source in
the registry is fetched on each run; nothing is a committed fixture.
Study harness: http://127.0.0.1:8769/study.html (voluntary; local export only).
Controlled comprehension/evidence harness: http://127.0.0.1:8769/research-study.html
(requires a reviewed packet; no packet is committed).

## Validation

```
python -m unittest -v                 # 43 tests
python browser_test.py                # live desktop + mobile E2E (Playwright/Chrome)
python demo_test.py                   # release-cleared demo: licence, provenance, outage
python mobile_timing.py --runs 3      # 400 kbps/400 ms before/after on one snapshot
python source_health.py --runs 3      # repeated live fetch success per demo source
python research_study_test.py         # 4 sequences / 8 rounds on synthetic fixture
python benchmark.py --runs 3          # latency + ranking-proxy output
python diagnostic.py                  # AI-assisted development diagnostic
```

Current measured state (2026-12-06): 453 retained records, 10 configured sources
(9 connected), 395 semantic events (A 238 / B 148 / C 9) with 43 multi-source
events, warm build 5.7 s, 46/46 tests, desktop/mobile browser checks pass. The
2026-12-05 fixture was 347 records / 303 events; reports dated that day describe
that snapshot. Mobile payload measured 2026-12-06: 589,386 → 73,680
bytes gzip (8.0×); median first card 13,679 → 3,375 ms (4.05×) at 400 kbps/400 ms
CDP emulation. Release-cleared demo: 26 records → 17 events, 8 feeds from 4
publishers, 3-minute brief = 4 events / 180 s; repeated live source check 23/24
(EMSC returns 502 upstream about one run in four). Tier labels are AI-assisted and
genuinely ambiguous: four independent readers agree unanimously on 53.8% of 104
headlines (Fleiss κ 0.560). Against the one reading made after tuning, the shipped
classifier scores 58.7%, with A recall 96%, C recall 19% and **zero** public-impact
items demoted to gossip. That last figure describes the tier step only: budget
limits, staleness and grouping can still keep an item out of the brief, so it is
not a promise that every warning appears. The release-cleared demo has no C items
at all (A 11 / B 6), so it cannot demonstrate the noise filter; that limitation is
stated rather than papered over. These are software measurements, not human
evidence. See
`docs/validation.md`, `docs/benchmark-2026-12-05.md`,
`docs/mobile-timing-2026-12-06.md`, `docs/source-coverage-2026-12-06.md`,
`docs/classification-eval-2026-12-06.md`,
`docs/evidence/source-health-2026-12-06.json` and
`docs/demo-release-cleared.md`.

The earlier 120-article / 112-semantic / 117-lexical figures are not reproducible
from a stored artifact and must not be cited as current evidence.

## Human evidence status

**0 human participants.** The protocol and harness exist
(`docs/user-study.md`), but no real-user, comprehension, time-saving or
cognitive-load result has been collected. Never present synthetic browser runs
or AI-assisted labels as human evidence.

A development-union snapshot (352 articles) was created on 2026-12-05; the
prospective lock was regenerated on 2026-12-06 after the final code change. The
earliest eligible held-out date is **2026-12-09 ICT**, so a completed human
evaluation is not expected before hand-in. Two independent Thai-speaking
reviewers and an adjudicator are still required.

## Next

- Confirm the paid competition seat and Aether element (login-walled).
- Recruit ≥3 non-team target users; scripts, consent language and a logging
  table are in `docs/recruitment-kit.md`; record date/place/action/words and a
  concrete before → after change; obtain consent before filming.
- Resolve media source reuse terms or keep any public demo limited to the
  release-cleared registry (`sources.demo.json`); explicit authorization is still
  required before public deployment.
- Capture a held-out snapshot on/after 2026-12-09 and run the blind protocol
  post-deadline; do not claim a held-out result before it exists.
- Record the ≤3 min video using the Thai script and slide deck
  (`docs/video-script-th.md`, `docs/video-slides.html`); complete the hand-in
  only with authorization and after filling `docs/submission-copy.md`.

See `docs/status-2026-12-06.md`, `docs/competition.md`,
`docs/competition-verified-2026-12-05.md`, `docs/submission-checklist.md`,
`docs/four-week-plan.md`, `docs/claim-ledger.md`, `docs/invariants.md`,
`docs/recruitment-kit.md`, `docs/tester-session-sheet-th.md`,
`docs/accessibility-2026-12-06.md`,
`docs/pitch-video-qa.md`, `docs/video-script-th.md`, `docs/video-slides.html`,
`docs/submission-copy.md`, `docs/security-audit.md`,
`docs/evaluation-results-2026-12-05.md` and `docs/evaluation-protocol.md`.
