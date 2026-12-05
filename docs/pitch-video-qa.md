# Pitch, demo video and Q&A — 2026-12-05

Everything here is a draft. It must not claim users, quotes, metrics or testimonials
that do not exist. Current honest status: working local prototype, 0 human
participants, 0 held-out human labels, 1 release-cleared source family (TMD open
data), no public deployment.

## One-sentence target customer (rubric requirement, currently a hypothesis)

> Thai university students and early-career professionals who need to follow
> public-interest news but have less than ten minutes a day, and who currently
> scroll chronological social feeds and miss official warnings or repeated coverage.

This sentence is a hypothesis, not a validated customer segment. It must be
replaced or confirmed by real interviews before it is presented as evidence.

## Problem framing

- Useful public information competes with engagement-optimised feeds and repeated
  coverage of the same event.
- A chronological feed gives no finite stopping point and no explicit uncertainty.
- Official warnings, policy changes and health/safety notices can be buried under
  entertainment and duplicate headlines.
- Existing products already aggregate and summarise news. PRISM does **not** claim
  novelty for finite feeds, clustering or summaries. The hypothesis to test is a
  Thai-first, attention-budgeted briefing that separates evidence quality,
  freshness and uncertainty, and never silently hides uncertain important news.

## Three-minute video script (target 165–175 s)

| Time | Visual | Narration / on-screen text |
|---:|---|---|
| 0:00–0:20 | PRISM home, 5-minute budget selected | "A day of Thai news does not fit in five minutes. Chronological feeds make that worse: no stopping point, no priority, no uncertainty." |
| 0:20–0:40 | Click 3 / 5 / 10 / 15 minutes | "PRISM asks how much time you actually have. It selects a finite set of cards under that budget instead of asking you to keep scrolling." |
| 0:40–1:10 | Open a card, evidence panel, source links, reason text | "Every card shows its sources, the ranking reason, an estimated reading cost and an explicit warning that grouping and classification come from headlines, not fact-checking." |
| 1:10–1:35 | C tab, then all tab | "Low-value gossip is de-prioritised, not censored. Uncertain items stay visible. The C view is always one click away." |
| 1:35–1:55 | Delta tab, mark read, new item appears | "Mark read and the delta view shows what actually changed, so returning users do not re-read the same event." |
| 1:55–2:15 | Official warning card with expiry and checked time | "Official notices carry their effective time, expiry and last verification. If the source cannot be freshly verified, the state fails closed instead of staying green." |
| 2:15–2:35 | Real user segment **only if recorded with consent** | "Here is a real target user completing the core task." If no consenting user was recorded, replace with a clearly labelled local demo and say: "We have not yet recorded a non-team user; that evidence is still missing." |
| 2:35–2:55 | Measured benchmark slide, limitations slide | "On our local snapshot: 347 records, 303 events, 4.0 s warm semantic build, 16 ms brief. These are software measurements, not proof of comprehension or time savings." |
| 2:55–3:00 | Close | "Next: three real users, a blind held-out evaluation, and lawful source clearance. PRISM: useful understanding per minute, without pretending to know the truth." |

Do not exceed 3:00. Rehearse to under 175 seconds. Host the video at a link that
works logged out. If a real user appears, obtain recorded consent and do not show
minors without guardian consent.

## Demo checklist (judge can complete the core task unaided)

1. Run `python prism.py ingest` immediately before the demo (the brief only shows
   items checked within 72 h), then start `python serve.py` (or
   `python serve.py --refresh-minutes 15`) and open `http://127.0.0.1:8769/`.
2. Set a 3-minute budget and confirm the reading-cost label.
3. Open one card's evidence panel, click an original source link, read the ranking
   reason and uncertainty note.
4. Switch to C and confirm low-value items are accessible, not deleted.
5. Mark a card read, switch to Delta and confirm it disappears.
6. Open the source-status panel and point out check age, content age and licence
   status. The TMD open-data source is the only one marked release-cleared.
7. Keep the demo to three visible core features: finite attention budget,
   explainable evidence/ranking, and delta/alert freshness.

## Q&A

**Is this just another news aggregator?**
No claim of novelty for aggregation. The testable difference is a finite,
explainable attention budget for Thai headlines with explicit uncertainty and
freshness. Ground News, Particle, Go Brief and others already do parts of this.

**How do you know it saves time?**
We do not yet. The harness exists, but 0 real participants have completed it.
We report software latency, not user time savings.

**How accurate is the A/B/C classifier?**
Only an in-sample, AI-assisted diagnostic exists: macro-F1 0.6486 on 104
development titles, thresholds tuned on the same data. It is not human gold and
not held-out. A prospective lock was created on 2026-12-05; the earliest eligible
test date is 2026-12-09. A held-out human result is **not expected before
submission**; the lock is for honest post-deadline work.

**What happens to uncertain or important unverified news?**
It stays visible with an uncertainty note. The classifier abstains to B on weak
evidence, and C suppression is conservative. We do not claim fact-checking.

**Can one sender cancel another sender's alert?**
No. CAP identity is `(sender, identifier, sent)`; a different sender cannot
supersede another sender's notice. This was a reproduced bug and now has a
regression test.

**Is the official warning always live?**
No. The UI fails closed: if the source check is older than 30 minutes or the
notice expires, the state becomes unknown/expired. There is no CAP signature
validation, so it is not a safety-critical system.

**Where does the data come from and can you redistribute it?**
Metadata from configured RSS feeds and TMD open-data APIs. The TMD open-data
datasets are Open Data Common (G0) and are release-cleared. Media RSS feeds and
TMD CAP RSS are not release-cleared; a public demo is blocked until their terms
are resolved. This is a real limitation, not a slide footnote.

**Why Thai-first?**
Thai headlines, typography, sources and official notices are the target. The
local multilingual E5-small model runs without paid inference or API keys.

**What is the cost?**
Local CPU and storage; no paid inference. Warm build is about 4 seconds for 347
records on this machine. Pairwise grouping is quadratic, so this design is not
claimed to scale to 10,000 articles/day without indexing and windowing.

**What did you learn from users?**
Nothing yet. We have 0 participants. The next step is at least three non-team
target users doing the core task, with date, place, action, exact words and a
before → after change. We will not invent that evidence.

**What is the four-week plan?**
See `docs/four-week-plan.md`: week 1 customer truth, week 2 lawful sources and
coverage, week 3 blind held-out evaluation, week 4 accessibility and
reproducibility, each with a decision gate. It contains no results.

## Claims we must not make

- "80% less noise", "70% time savings", "improves comprehension", "verified news",
  "fact-checked", "detects fake news", "works at scale", "users love it".
- Any participant quote, count or before/after result that was not actually recorded.
- Any statement that all sources are legally cleared.
