# Competition execution and handoff

Deadline **10 Dec 2026 18:00** (timezone inferred, not printed). Official:
https://www.passionseed.org/hackathon/elemental/guidebook

Verified rules, discrepancies and the literal rubric wording are in
`docs/competition-verified-2026-12-05.md`. Current submission state is in
`docs/submission-checklist.md`.

Key corrections to earlier assumptions:

- Registration closed 4 Dec 23:59. Seat/roster/element state is behind the
  participant login and **cannot be verified from outside**. This is blocker #1.
- Hand-in is a **video link + short description** on the participant page. The
  guidebook does not ask for a repository; "private submission" was an
  unverified assumption.
- No public-deployment rule is published, but the 35% criterion's 5/5 descriptor
  requires a judge to open a link and complete the core task unaided. A loopback
  demo is not judge-accessible.
- The video rule is literally "a clip ≤3 min". The on-camera user expectation
  comes from the 10% descriptor ("at least 1 user actually did it"), not a
  separate video rule.
- The 30% criterion requires **≥3 non-team people to try the product**, not just
  be interviewed. Interviews alone are 3/5, not 5/5.
- The four-week plan and one-sentence target customer are literal 25% rubric
  requirements.

## Rubric status

| Criterion | Available now | Remaining |
|---|---|---|
| Working product (35%) | Real RSS/open-data ingestion, E5 classification, cautious grouping, finite brief, source links, delta, CAP lifecycle checks, browser E2E | Public judge-openable link, lawful media source terms, explicit deployment authorization |
| Actual people evidence (30%) | Protocol + counterbalanced harness; 4-sequence synthetic software check | ≥3 real non-team users, ≥1 on camera, before → after evidence. Currently 0 |
| Problem understanding (25%) | Aether fit, source/competitor research, explicit uncertainty, one-sentence hypothesis | Real interviews, confirmed customer segment, four-week plan finalization |
| Presentation (10%) | Pitch/video script and Q&A draft | Recorded ≤3 min video, hosted link, short description |

## Architecture

Operator-approved RSS/open-data endpoints → bounded parser → canonical metadata
and revision history → SQLite embedding cache (local multilingual E5-small) →
complete-link grouping and related suggestions → separate category and value
labels → score plus 0/1 knapsack → static Thai interface served by loopback HTTP.

CAP notices use sender/identifier/sent identity, effective/expiry checks and
explicit references. Release-cleared paths are the TMD open-data adapter and
CC BY-SA Wikipedia timelines (demo mode); media RSS and TMD CAP RSS are private
research only. No paid inference, accounts, telemetry, generated article facts or
full texts. Source links are not independent claim verification.

## Pitch

Problem: useful public information competes with engagement-seeking content and
repeated coverage. Hypothesis: a finite, explainable attention budget for Thai
headlines can reduce time-to-understanding without hiding uncertain important
news. Demo: set 3 minutes, open source links and ranking reason, inspect official
warning expiry, mark read and see the delta view. Evidence: measured software
benchmark with transparent caveats. Human study only after real collection.

Full script, shot list and Q&A: `docs/pitch-video-qa.md`.

## Priorities through deadline

- **5 Dec:** security regressions fixed; sources re-verified; TMD open-data
  adapter added; prospective evaluation lock created; benchmark and browser
  tests run. Done.
- **6 Dec (agent work done):** verified an upcoming official warning now stays
  in the brief; added accessibility/keyboard checks and a bounded contrast record;
  wrote the recruitment kit, claim ledger and standalone four-week plan; re-checked
  the guidebook (no rule change; extra mentor Q&A 9 Dec 17:00–18:00); pushed
  commits `d8a2c35` and `dd3e86c`. Human-only work remains: confirm seat/roster,
  recruit 3–5 target users, resolve source licensing, ask about IP/minor consent.
- **7 Dec:** run real user sessions; capture date/place/action/words and
  before → after; revise the one-sentence customer and four-week plan.
- **8 Dec:** attend Aether Q&A; harden the demo. Do not expect a held-out
  human result before hand-in (earliest eligible cohort is 9 Dec).
- **9 Dec:** record and rehearse the ≤3 min video; verify a judge-openable link
  if public deployment is authorized. Optional mentor Q&A 17:00–18:00 (Google
  Meet, no booking). Optionally capture the held-out cohort, but only after the
  submission-critical work is done.
- **10 Dec:** verify hand-in fields and submit only with explicit authorization.

## Costs / scaling

Current API inference charge is zero, not zero operating cost. CPU and storage
are local. Measured warm semantic build: 3.3–4.0 s median / up to 4.31 s p95
across three 3-run batches for 347 records on this machine; lexical 3.3–3.9 s;
5-minute brief 0.011–0.016 s.
Pairwise clustering is O(n²) in the working set; do not claim scale to 10,000/day
without candidate indexing and windowing. See `docs/benchmark-2026-12-05.md`.

## Constraints and risks

Headline-only classifier; uncertainty is not a calibrated probability. No claim
ledger, full-text verification, independently confirmed perspectives or policy
outcome tracker. Reading estimates are not user-calibrated. Media source terms
must be resolved before public release. Network requests are limited to
configured feeds and official allowlisted paths, no redirects, bounded payloads;
API binds loopback. Untrusted strings are rendered as text. This is not a
complete security audit. No guaranteed winning claim.
