# Pitch, demo video and Q&A — 2026-12-05

Everything here is a draft. It must not claim users, quotes, metrics or testimonials
that do not exist. Current honest status: working prototype with a **public demo
link** (https://i-am-shadow01.github.io/PRISM/, a dated snapshot rebuilt every 30
minutes and on every push from release-cleared sources), 0 human participants,
0 held-out human labels, and two
release-cleared content paths (TMD open data and CC BY-SA Wikipedia timelines).

Thai recording script and slides: `docs/video-script-th.md`,
`docs/video-slides.html`. Paste-ready hand-in text: `docs/submission-copy.md`.

## One-sentence target customer (rubric requirement, currently a hypothesis)

> Thai university students and early-career professionals who need to follow
> public-interest news but have less than ten minutes a day, and who currently
> scroll chronological social feeds and miss official warnings or repeated coverage.

This sentence is a hypothesis, not a validated customer segment. It must be
replaced or confirmed by real interviews before it is presented as evidence.

## Problem framing

- Aether's brief explicitly includes apps designed to keep users scrolling and
  the spread of fake/AI content. PRISM addresses the attention side: a deliberate
  stopping rule and explicit uncertainty, not fake-news detection.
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
| 0:40–1:10 | Open the Wikipedia-backed card, evidence panel, cited original, licence | "Every card shows its sources, the ranking reason, an estimated reading cost and an explicit warning that grouping and classification come from headlines, not fact-checking. This card links the pinned Wikipedia revision, the original article it cites, and the CC BY-SA licence." |
| 1:10–1:35 | C tab, then all tab | "Low-value gossip is de-prioritised, not censored. Uncertain items stay visible. The C view is always one click away." |
| 1:35–1:55 | Delta tab, mark read, new item appears | "Mark read and the delta view shows what actually changed, so returning users do not re-read the same event." |
| 1:55–2:15 | Source-status panel, TMD forecast card, licence labels | "Official sources show check age, content age and licence. When a notice cannot be freshly verified, it fails closed instead of staying green. This demo serves only release-cleared TMD open data and CC BY-SA Wikipedia timelines." |
| 2:15–2:35 | Real user segment **only if recorded with consent** | "Here is a real target user completing the core task." If no consenting user was recorded, replace with a clearly labelled local demo and say: "We have not yet recorded a non-team user; that evidence is still missing." |
| 2:35–2:55 | Measured benchmark slide, limitations slide | "On the release-cleared demo: 26 records become 17 events, and the 3-minute brief is four cards totalling 180 estimated seconds. On the full private snapshot, gzip cut the mobile payload 8× and first-card time 4.05× under a throttled 400 kbps profile; the demo improved 1.85×. These are software measurements, not proof of comprehension or time savings." |
| 2:55–3:00 | Close | "Next: three real users, a blind held-out evaluation, and clearance for general-news sources. PRISM: useful understanding per minute, without pretending to know the truth." |

Do not exceed 3:00. Rehearse to under 175 seconds. Host the video at a link that
works logged out. If a real user appears, obtain recorded consent and do not show
minors without guardian consent.

### Recording setup

- 1920×1080 or 1440×900, browser zoom 100–110%, Thai font installed, no personal
  tabs, bookmarks, notifications or chat windows visible.
- Rehearse once with the screen recorder on; check that Thai text is sharp and the
  cursor is visible. Do not speed up or cut the live demo in a way that hides a
  failure.
- If a feed is down during recording, say so and show the cached snapshot; do not
  pretend the source is live. Run `python prism.py ingest --demo` and
  `python prism.py build --demo` before recording, then `python serve.py --demo`;
  keep the last good `data-demo/events.json`.
- Show only the three core features: finite budget, evidence/ranking reason,
  delta/alert freshness. Close other tabs.
- If no real user was recorded, explicitly say so on camera; replace the segment
  with a labelled local demo. Do not stage a fake participant.

## Demo checklist (judge can complete the core task unaided)

1. Run `python prism.py ingest --demo` and `python prism.py build --demo`
   immediately before the demo, then start `python serve.py --demo` and open
   `http://127.0.0.1:8769/`. For the private research view use
   `python prism.py ingest` / `python serve.py`; do not present it publicly.
2. Set a 3-minute budget and confirm the reading-cost label.
3. Open one Wikipedia-backed card's evidence panel, click a cited original link,
   read the ranking reason, uncertainty note, licence and change notice.
4. Switch to C and confirm low-value items are accessible, not deleted.
5. Mark a card read, switch to Delta and confirm it disappears.
6. Open the source-status panel and point out check age, content age and licence
   status. TMD open data and Wikipedia timelines are marked release-cleared; no
   media RSS is served in demo mode.
7. Keep the demo to three visible core features: finite attention budget,
   explainable evidence/ranking, and delta/alert freshness.

## Questions for the mentor / organizer sessions (8–9 Dec)

Ask these in the team voice room or the public Q&A; do not DM mentors.

1. **Judge access:** For the 35% criterion, may the judge link be a temporary
   tunnel to a locally hosted prototype, or do you require a stable public host?
   If public hosting is required, is a free tier acceptable?
2. **Source licensing:** The release-cleared demo uses CC BY-SA 4.0 Wikipedia
   timelines with revision-pinned attribution plus TMD Open Data Common (G0).
   Media RSS is excluded. Do you require written permission for every feed shown
   in the demo, or is a metadata-only research demo acceptable?
3. **Pre-existing code / IP:** We have our own private repo and prior prototype
   code. What must be disclosed as pre-existing, and who owns the submission?
4. **Real-user evidence:** If a participant is recorded, what consent wording and
   data-retention rule do you require? Are minors allowed with guardian consent?
5. **Video content:** Must the ≤3-minute clip show a real user operating the
   product, or is that only a 10% rubric descriptor? Can we state limitations and
   missing evidence on camera?
6. **Hand-in mechanics:** What exactly is submitted — video link + short
   description only, or also a repo/demo URL? What happens if the participant
   page is inaccessible near the deadline?
7. **Qualifier conflict:** The 8 Dec qualifier is onsite 19:00–21:00 and the Aether
   Q&A is online 19:00–20:00. If we completed ≥2 mentor talks, are we exempt from
   the qualifier? How will Demo Day invitations be sent?

Record the answers with date and speaker; update `docs/competition-verified-2026-12-05.md`
and the submission checklist only from what was actually said.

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
The demo uses two release-cleared paths: Thai/English Wikipedia timelines under
CC BY-SA 4.0 (attributed, licence-linked, revision-pinned, with links to cited
originals) and TMD open-data APIs under Open Data Common (G0). The private
research registry also ingests media RSS and TMD CAP RSS, which are **not**
release-cleared; those are excluded from demo mode and a public general-news demo
remains blocked until their terms are resolved. This is a real limitation, not a
slide footnote.

**Why Thai-first?**
Thai headlines, typography, sources and official notices are the target. The
local multilingual E5-small model runs without paid inference or API keys.

**What is the cost?**
Local CPU and storage; no paid inference. Warm build is about 6 seconds for 453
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
