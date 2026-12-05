# Competition research and launch gates — 2026-12-04 ICT

> Superseded in part by `docs/competition-verified-2026-12-05.md`, which re-fetched
> the official guidebook. Use the verified file for rules, weights, deadlines and
> submission mechanics. This file remains as the earlier competitor/problem research.

Research scope: public organizer pages, original product pages, original survey reports. Checked against PRISM HEAD `91c9722` and its README / docs. No participant accounts, private channels or submissions inspected. No user-study outcomes are claimed here.

## Current official rules (critical)

**Read the [opening-night guidebook](https://www.passionseed.org/hackathon/elemental/guidebook) first.** Direct public HTTP fetch with Python urllib returned HTTP 200 and full Thai rendered HTML on 4 Dec, after the public search index failed to open it. This is more specific and newer than the [landing page](https://www.passionseed.org/hackathon/elemental) and supersedes the older [co-host proposal](https://brain.passionseed.org/hackathon-csii-proposal-th) where dates differ. The guidebook and landing page agree on the 10 Dec 18:00 ICT final deadline.

| Item | Verified or qualified |
|---|---|
| Eligibility | M.3–M.6, 2–5 members; solo applicants can be matched. Registration closes 4 Dec 23:59 ICT; paid registration confirms seat. Under-20 applicants need parental permission. |
| Theme | Choose ONE element on submission for specialist judging; problem board allows other problems within an element or combining elements. |
| Deliverable | Video no longer than **3 minutes** by **10 Dec 18:00 ICT**. Full-score product rubric requires judge to open a link and independently complete the main task. |
| Evidence | Interview and test with at least **3 people outside the team**, including concrete feedback and evidence of whether the prototype helps. |
| Mentor | Aim for **2** 30-minute team conversations; book from participant home. Group/team voice, no private individual messages. |
| Schedule | Workshops 5 Dec 10:00 and 19:00. Guidebook lists presentation workshop **7 Dec 19:00**, unlike landing page (6 Dec); verify Discord notice. Builds/testing 6–10 Dec, nightly team campfire. |
| Aether Q&A | **8 Dec 19:00–20:00** ICT with Panthipa Suksirisorn (พี่พา), Psyche Integration, via group Google Meet; guidebook lists it open without booking. |
| Qualifier | Guidebook adds **8 Dec 19:00–21:00** at CSII, 10 min/team, selects 20 teams for Demo Day; teams that have already spoken to mentors do not need to attend. Confirm the invitation procedure with organizer. |
| Final | Judging 11 Dec; invitation-only Demo Day 12 Dec 13:00–17:00 ICT at CSII Chulalongkorn University, results announced. Guidebook says all submitters get certificates. |
| Awards | Guidebook total 48,000 THB includes extra in-kind awards; landing page 20,000 THB lists core prizes. First place 7,000 THB cash + 3,000 THB Claude credit and Request for Winners. |

Sources: [official guidebook](https://www.passionseed.org/hackathon/elemental/guidebook), [landing page](https://www.passionseed.org/hackathon/elemental), [problem board](https://www.passionseed.org/hackathon/elemental/problems).

### Actual submission workflow and blockers

Organizer's public [product log](https://brain.passionseed.org/product-log) entries on 1 Dec document the updated 18:00 deadline and web hand-in once per team after every paid teammate completes start questionnaire and parental sign-off where applicable. Research permission is separate and optional; declining must not be treated as disqualification. The [decision log](https://brain.passionseed.org/decisions/log) 30 Nov entry describes a video URL and short description on a participant web page (old 23:00 time is superseded by current guidebook); some entries expressly mention migrations pending, so actual account readiness and live form fields are still unverified. Check each teammate's status in the authenticated home. Confirm allowed video hosting/visibility, exact URL field, external demo hosting/access, IP/open-source rules, pre-existing-code policy and any other form requirements with organizer before submission. No automatic submission or posting.

The product log 4 Dec reports a private team board with six fields: target people, real conversations, problem, planned features, testing, willingness to use; `/tester` notes may feed the board. Some rollout switches are pending, so verify availability in Discord rather than assume. Use the board to preserve contemporaneous evidence. Never invent notes, testers or quotations.

## Exact rubric and practical mapping

Weights from [official guidebook](https://www.passionseed.org/hackathon/elemental/guidebook); scoring uses 1–5 with intermediate 2/4. Below are paraphrases of the top-level criteria, not an official translation. Merely checking boxes is insufficient.

| Criterion | Weight | Full-score target | PRISM evidence gap / action |
|---|---:|---|---|
| Working product | 35 | Judge independently completes core task at provided URL, at most three features, actual user succeeds and wants reuse | Current local-only demo is insufficient for independent remote judges. Produce an authorized accessible, approved-source demo. Keep visible feature count <=3. |
| Evidence from people | 30 | At least 3 external interview/test participants; current workaround consumes time or money; clear feedback-linked before/after change | Current docs report 0 real participants. Recruit >=3 urgently, preferably more for uncertainty; record specific behaviors and changes; repeat tasks after changes. |
| Problem understanding | 25 | One target customer, their job, pain, current workaround in one clear statement; credible 4-week plan | Test a narrow target and interview first. Do not assume all Thai news consumers are users. |
| Presentation | 10 | Problem, demonstration, changed behavior, next steps clear within 3 min; at least one actual user operates product | Record a consenting actual user, genuine evidence and short pitch. Do not simulate user footage or fabricate quotes. |

The rubric gives 65% to product and human evidence. The highest-scoring product is deliberately limited to three features, so additional dashboards and speculative AI functionality may hurt focus. Score impact hypothesis only; no guarantee of winning.

**Proposed 3 product features** (decision to validate in interviews, not official requirement beyond <=3): (1) choose a finite time budget and see ranked public-interest brief, (2) inspect grouped source links and evidence freshness, (3) mark read and see changes without rereading old news. Classification, embeddings, knapsack and CAP expiry are supporting mechanisms, not additional user-facing features. Keep all headlines accessible and suppress only conservative low-priority cases; civic safety notices must not be silently hidden. Do not market as a truth detector.

## Aether fit and empirical problem evidence

The organizer [problem board](https://www.passionseed.org/hackathon/elemental/problems) names compulsive scrolling, misinformation, synthetic media and AI energy costs under Aether. PRISM fits most directly under attention waste from feed design. Provenance and source links help users inspect reporting but do not establish factual correctness or detect deepfakes. The Aether owner named in the guidebook is Panthipa Suksirisorn (พันธุ์ทิพา สุขสิริสรณ์), a systems-oriented human behavior researcher. Bring actual usage patterns and proposed measures to her Q&A.

Primary external evidence (survey results, not PRISM outcomes):

| Evidence | Interpretation / limits |
|---|---|
| [Reuters Institute Digital News Report 2026: Thailand](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/thailand): 47% trust in news, down from 50–55% in 2021–25; 43% pay most attention to creators vs 26% mainstream brands (comparison across 24 surveyed markets). | Thai news discovery and trust are relevant; these are survey percentages, not causal proof of overload. Search excerpt verified; opening the original page via web tool failed. |
| [Reuters Institute 2026 executive summary](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/dnr-executive-summary): 42% sometimes/often avoid news across markets, versus 29% in 2017; over half of respondents in Thailand and Kenya use TikTok for news. | Global avoidance rate is not a Thailand-specific percentage and is not necessarily caused by scrolling. Search excerpt verified, full web open failed. |
| [Reuters Institute Digital News Report 2025: Thailand](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2025/thailand): 88% accessed news online weekly; 43% preferred watching news vs 32% reading. | Survey of online news audiences; avoid generalizing to every Thai or to minors. Text-based product is a choice that must be tested. |
| [Reuters Institute 2026 news video study](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/broadcast-streaming-platforms-changing-landscape-news-video): Thailand among markets with >80% weekly online news video use. | Supports need to test whether target group wants a text briefing instead of video; no causal claim. |

The specific target and pain remain hypotheses. Suggested target: Thai students or young adults who actively want to keep up with civic news but already spend too much time searching across sources. Pick one after interviews, and describe recent observed behavior rather than broad demographic guesses. Do not quote 42% as Thai avoidance or use energy/scam figures as evidence of PRISM's user impact.

## Competitor matrix (verified public capabilities)

This is a qualitative desk review, not hands-on comparative testing. A feature not mentioned in a public page is **unknown**, not absent. Vendor marketing claims are attributed, not independently measured.

| Product | Publicly documented overlap | What PRISM must test rather than claim |
|---|---|---|
| [Go Brief](https://gobrief.app/vs/smartnews) / [app listing](https://apps.apple.com/vn/app/go-brief-ai-news-digest/id6771699573) | A finite five-minute daily AI news digest and no endless feed. | Direct anti-scroll competitor. Finite news consumption is not novel. Compare adjustable budget and Thai civic utility, using real tasks. |
| [Ground News](https://ground.news/bias-bar) / [rating system](https://ground.news/app/rating-system) | Aggregates reporting of the same story, exposes publication-level bias and coverage differences. | Grouping and source comparison already exist; PRISM has not validated perspective balance. |
| [Particle](https://particle.news/landing) | Multi-source synthesized news summaries, perspectives. | Multi-source reading is not unique; PRISM does not generate verified summaries. |
| [KHAO](https://khao.ai/) / [Thai example](https://khao.ai/th/news/2026-12-04/675205) | Thai/English AI news, source aggregation and source list ranked by claimed reliability. | Thai aggregation and provenance already exist. Test public-interest ranking, explicit abstention and bounded workload. |
| [KhaoHub](https://khaohub.com/) / [daily page](https://khaohub.com/daily) | Thai portal, news categories, summaries and source attribution; also public policy and breaking stories. | Local news aggregation and public policy coverage already exist. Test efficiency with a fixed budget. |
| [ActiveGraph](https://activegraph.app/about/) | Indexed about page describes curated chronological event developments, source links and attributed disputed figures. | Event timelines and links already exist; **current live root returned a finance-tool page** while the search index showed news. Availability/identity unresolved; do not call it an active current news competitor without checking. |

No evidence supports claims that PRISM is the first Thai news aggregator, first finite news feed, first source-aware news service, or superior to these products. The proposed differentiator is a combination of adjustable budget optimization, Thai public-interest priority, inspectable freshness/provenance and independently measured task efficiency. Each must be demonstrated; novelty and superiority are unproven.

## Minimum credible evaluation before 10 Dec

- Interview at least 3 non-team actual target users; use recent incidents: last time they tried to follow an issue, source(s), minutes, what they missed, workaround, what made it difficult. Avoid leading questions and collect only consented, minimal data. For minors, obtain appropriate guardian permission as well as assent; do not publish identifying information without separate consent.
- Freeze two matched, date-disjoint story sets and answer keys before testing. Compare baseline ordinary chronological browsing with PRISM at the same time budget, randomly/counterbalance which comes first. Keep equivalent topic coverage and difficulty; use real linked sources and a no-answer option.
- Primary outcome: correctly answered important facts / actual elapsed minute; secondary: exact answer count, important-item omissions, source-finding correctness, repeat-use willingness, false suppression. Report denominators, paired observations, median and range; small samples are descriptive. Record one specific change triggered by user feedback and repeat the relevant task.
- Product scores and model diagnostics are different. For 3 participants, do not claim population-level statistical significance. Existing `docs/validation.md` is a development diagnostic with AI labels and 0 humans, not independent user evidence.
- Make a safe judge-accessible URL with a frozen reproducible demo and real user walkthrough; maintain a private copy of actual evidence. Request consent before filming, publishing or uploading participants' personal material. No unauthorized public deployment.
- Four-week plan proposal: week 1 interviews and approved sources; week 2 blind annotation and classifier/grouping fixes; week 3 consented larger pilot and accessible hosting; week 4 compare measured outcomes, publish limitations and decide whether to expand.

### 3-minute pitch structure (180 s maximum)
0–25 s: one target user's actual problem and existing workaround; 25–100 s: real independent usage of the three features; 100–145 s: real before/after improvement and numbers with sample size; 145–165 s: competitor distinction and limitations; 165–180 s: 4-week follow-up. Rehearse to <175 s. If results are negative, report them and the adjustment; no synthetic participants or guaranteed impact.

### Immediate checkpoints
1. Check registration/parent consent and actual submission form tonight; registration closes 23:59 ICT on 4 Dec.
2. Arrange 3 or more target users and two mentor talks; prepare for Aether Q&A on 8 Dec.
3. Obtain organizer clarification of pre-existing code, exact submission fields, hosting, eligibility and schedule discrepancies.
4. Prioritize working independent demo and credible user outcomes over additional features.
