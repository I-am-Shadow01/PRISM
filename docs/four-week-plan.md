# Four-week plan — after the hackathon

Required by the 25% "problem understanding" criterion. This is a plan, not a result.
No item below is claimed as done. Dates assume a start on 2026-12-11.

## Target customer (hypothesis to confirm in week 1)

> Thai university students who follow public-interest news from a phone every day,
> have under ten minutes at a time, and currently scroll a chronological feed that
> gives no stopping point and no signal about what is important or unverified.

One group only. "Early-career professionals" and "all news" were deliberately cut:
combined, the sentence is too broad to test. The one-sentence statement, the
interview questions that would falsify it, and the honesty rules live in
`docs/problem-statement.md`.

Why this group: reachable within the hackathon window, already has the reading
habit, and is directly exposed to the infinite-feed problem in the Aether brief.
The hypothesis is not yet validated by real interviews, so week 1 exists to
confirm, narrow or replace it.

## Week 1 (11–17 Dec) — customer truth before features

- Interview 5–8 people from the hypothesised group about the last time they
  followed a news event: what they opened, when, on which device, what they
  missed, what they did next. Behaviour, not opinions.
- Watch 3 of them complete the core task unaided; record date, action, exact
  words and the before → after change.
- Keep at most three visible features. Cut anything a participant did not use.
- Fix the single highest-cost friction found and re-measure the same task.
- **Gate:** at least one measured before/after on one real task, plus a written
  decision to keep, narrow or replace the target customer.

## Week 2 (18–24 Dec) — lawful sources and coverage

- Record a written basis for every source the demo serves: licence, permission
  or a clearly lawful alternative. Remove anything unresolved.
- Add at least one independent primary source (official notice or open data),
  not a syndicated copy of an existing feed.
- Measure freshness, duplicate rate and syndication rate per source; stop
  counting copies as independent evidence.
- **Gate:** every served source has a recorded reuse basis and a measured
  freshness/duplication figure.

## Week 3 (25–31 Dec) — blind held-out evaluation

- Freeze code and data before looking at the test cohort; use a date-disjoint
  cohort after two complete intervening Bangkok calendar days.
- Two independent Thai-speaking reviewers label events blind; a third
  adjudicates disagreements. Report agreement.
- Compare chronological, lexical, semantic, greedy and budget ranking on
  macro-F1, A-recall, false suppression, clustering precision/recall/F1, NDCG,
  latency percentiles and cost.
- **Gate:** one pre-registered table with denominators, missing-data handling
  and limitations. Negative results stay in.

## Week 4 (1–7 Jan) — accessibility, reliability, reproducibility

- Thai typography and mobile pass with real assistive-technology users where
  possible; keyboard, focus, contrast and screen-reader spot checks.
- Adversarial tests: corrupted cache, concurrent writes, XSS, unsafe redirects,
  oversized payloads, stale/missing CAP fields.
- Publish a cost model and a limitations page next to the numbers.
- **Gate:** an independent reviewer can reproduce the build and every reported
  number from the repository alone.

## What is explicitly out of scope

- Any superiority claim over Go Brief, Ground News, KHAO AI, KhaoHub or others.
- Population-level significance from a small sample.
- "Truth detection", fact-checking guarantees or safety-critical use.
- Scale claims beyond the measured working set; pairwise grouping is quadratic.

## Decision points

| Date | Decision | Evidence needed |
|---|---|---|
| 17 Dec | Keep/narrow/replace target customer | 3 observed sessions + quotes |
| 24 Dec | Which sources may be served publicly | Written licence/permission notes |
| 31 Dec | Does the attention budget beat chronological on the pre-registered table? | Blind labels + agreement |
| 7 Jan | Ship, iterate or stop | Reproduction by an outsider |
