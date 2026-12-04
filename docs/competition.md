# Competition execution and handoff

Deadline 10 Dec 2026 18:00 ICT. Official:
https://www.passionseed.org/hackathon/elemental .
Register by 4 Dec 23:59 ICT. Verify the private submission instructions,
IP terms, video duration, judging weights and team registration status.

## Rubric / deliverables

| Criterion | Available | Remaining |
|---|---|---|
| Working product | Real RSS/CAP ingestion, E5 classification, cautious clustering, finite brief, source links, delta | Licensing, stronger article context, live demo, deployment |
| Actual user evidence | Counterbalanced local study harness | Real participants, blind annotation, comprehension protocol |
| Problem understanding | Aether fit, initial competitor research | Interviews and verified local attention/overload evidence |
| Presentation | Narrative and demo outline below | Slides, recording, confirmed submission format |

## Architecture

Operator-approved RSS endpoints -> bounded parser -> canonical metadata and
revision history -> SQLite embedding cache (local E5) -> complete-link grouping
and related suggestions -> separate category and value labels -> score plus
0/1 knapsack -> static Thai interface served by loopback HTTP.
CAP primary source expiry/update fields are checked at ingestion and API serving.
No paid inference, accounts, telemetry, generated article facts, or full texts.
Source URL links are not independent claim verification.

## Pitch draft

Problem: useful information competes with attention-seeking content and repeated
coverage. Hypothesis: rank public utility instead of clicks and give people a
finite briefing. Demo: set 3 minutes, open original source links and ranking
explanation, inspect official CAP expiry, mark read then see the delta view.
Evidence: actual development benchmark with transparent caveats. Show human
study only after actual collection. End with goal of useful understanding per
minute. Avoid promising truth detection or guaranteed impact.

## Priorities through deadline

5 Dec: verify source licenses; add diverse primary sources; freeze held-out data;
recruit reviewers and consenting participants. Check official requirements.
6–7 Dec: measure held-out classification/grouping, improve based on development
data only; collect user results and compare equal-budget baselines.
8 Dec: harden and deploy approved-source demo if public release authorized.
9 Dec: pitch, video, cost model and rehearsal. 10 Dec: verify deliverables
and submit only with explicit permission.

## Costs / scaling

Current API inference charge is zero, not zero operating cost. CPU and storage
are local. A rough extrapolation from 148 embeddings in 9.565 s cold build is
6.46/64.6/646 s for 100/1,000/10,000 embeddings; not a measured throughput
forecast. Model startup, article lengths, cache misses, pair comparisons and
hardware differ. Pairwise clustering is O(n^2) in the working set, so do not
claim this design scales to 10,000/day; benchmark sliding windows and indexed
candidate retrieval before production.

## Constraints and risks

Headline-only classifier; uncertainty is not calibrated probability. No claim
ledger, full semantic summaries, independently confirmed perspectives, or
policy outcome tracker yet. Reading estimates not user-calibrated. Source terms
must be checked before publication. No automatic official submission. Network
requests limited to configured feeds and official CAP paths, no redirects,
bounded XML; API binds loopback. Untrusted strings rendered as text. Not a
complete security audit. GitHub repository creation unavailable through
connected GitHub action; browser requires login. Parallel worker quota blocked
new agents. Never expose secrets or bypass authorization.
