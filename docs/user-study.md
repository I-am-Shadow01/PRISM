# Controlled PRISM user study

Status: protocol and harness, **zero human participants**. No measured benefit yet.

## 2026-12-05 update

- The four counterbalanced sequences were exercised end-to-end in a real browser
  with a synthetic fixture packet (`python research_study_test.py`): 4 sequences,
  8 reading rounds, no page errors, fixture export correctly blocked. This is a
  software check, not participant data.
- No reviewed real-news packet is committed. Preparing one requires two
  independent Thai reviewers, legally reusable excerpts or reviewer-written
  faithful extracts, checked answers and a frozen SHA-256. Do not substitute
  publisher text or model-generated questions for that review.
- Recruitment target: at least 3 non-team target users for the competition
  evidence minimum (20 for the fuller study if feasible). Record date, place,
  action, exact words and a before → after change; do not invent quotes.
  Ready-to-use scripts, consent language and a logging table:
  `docs/recruitment-kit.md`.


Open `/research-study.html` on the local server. This alternate harness uses a frozen, locally imported JSON packet, not the live feed. It compares score-ranked/grouped cards against ordinary chronological cards, with identical card content available in both conditions. This isolates presentation and prioritization; it does not evaluate the full live knapsack briefing, browsing across external sites, fact checking, or long-term retention.

## Preparation and eligibility

Two independent Thai-language reviewers should select two nonoverlapping sets of real news events (4–30 source cards each), match difficulty, topic mix, length, source types and duplicate coverage, and independently draft at least two comprehension and two evidence questions per packet. Use legally reusable excerpts or reviewer-written faithful extracts with original URLs; check every answer against the actual source, resolve disagreements, record provenance and review decisions separately. Evidence questions should require choosing what a source supports, recognizing an unconfirmed claim, or distinguishing original evidence from repeated reporting. Do not ask for publisher names alone. Keep scores and groups from a frozen PRISM run; do not tune against the evaluation questions. Freeze the exact JSON bytes and SHA-256 before recruiting. Do not use live urgent alerts as safety advice. Pilot with separate consenting volunteers; freeze a revised version before the main study, and exclude pilot results from the main analysis.

Schema (descriptive, not a real news dataset):

- Root: `version: 1`, unique string `id`, boolean `fixture`, array `packets` (exactly two).
- Packet: unique string `id`, array `cards`, array `questions`.
- Card: globally unique string `id`, nonempty `title`, `publisher`, `excerpt`, `url` (HTTP/S, globally unique), ISO date string `published`, finite numeric `score`, nonempty string `group`.
- Question: globally unique string `id`, `kind` ("comprehension" or "evidence"), `prompt`, exactly four distinct nonempty string `options`, zero-based integer `answer` (0–3), array `evidence` of supporting card IDs from its packet, nonempty `rationale`. The UI adds "ไม่ทราบ" as option 4, scored incorrect.
- Both packets must have equal card counts and question counts by kind. The program validates structure, not truth, difficulty, event disjointness, or reviewer independence. Browser test fixtures must set `fixture:true`; they cannot export participant records.

## Run

Recruit at least 20 consenting participants if feasible, ideally a multiple of four. Provide appropriate guardian consent and participant assent for minors under applicable school rules; participation is voluntary and unrelated to grades. Avoid names, emails, demographics, device fingerprints and free text. Keep consent administration separate from anonymous files. Explain that downloading does not submit anything, and allow withdrawal before sharing; after sharing provide the random participant ID to request deletion. Use an identical device/browser setting and quiet room when feasible.

Allocate the four sequences in randomly shuffled blocks of four, independently of ability or preference. The facilitator selects the assigned sequence at setup (the page does not balance assignments automatically).

| Sequence | Round 1 | Round 2 |
|---|---|---|
| 1 | A ranked | B chronological |
| 2 | A chronological | B ranked |
| 3 | B ranked | A chronological |
| 4 | B chronological | A ranked |

Read for at most 180 seconds per round; early completion is allowed. Both methods present every card; ranked mode groups and orders by score, chronological orders by date. Excerpts and provenance URLs are visible, external browsing is prohibited during reading so both conditions have equal content. After reading, cards are removed and participants answer without returning to them. No feedback before both rounds finish. Standardize instructions and breaks; report deviations, incomplete sessions, and sequence counts. Participants must not inspect the packet answer key or browser developer tools. The harness is not a secure examination system.

## Analysis plan

Primary outcome: within-person difference (ranked minus chronological) in comprehension accuracy (correct / questions). Secondary: evidence accuracy and reading time; report answering time separately, and descriptive correct answers per reading minute (unstable for very short times; avoid using as primary). Include incorrect and unknown answers in the denominator. Report participant counts, both condition means, paired differences and a 95% paired bootstrap interval (resample participants, fixed seed, 10,000 draws); for small samples report individual paired points and uncertainty without strong causal claims. Examine sequence and packet effects descriptively. Use only complete, consenting, nonfixture records with the frozen hash, unique random IDs, valid sequences, card IDs and all questions; recompute scores from the locked key rather than trusting exported correctness. Report exclusions and reasons; no selective omission based on score or duration. Predefine the study end date and sample target before collecting, do not stop early for favorable results.

Export includes random participant ID, packet hash, sequence, round modes, displayed card IDs, selected option indices, correctness and timing. No storage or telemetry by the harness; ordinary HTTP access logs may still exist, so use local loopback for study sessions. Store shared JSON privately with access restricted to the study team; set a retention deadline (e.g. 30 days after judging) and delete raw exports after it. Report aggregates only. The fixture flag is a UI guard, not tamper-proof provenance; synthetic tests must never enter the human results folder.

Limitations: packet authors know answers; participants cannot be fully blinded to layout; self-paced completion and small convenience samples may bias results; browser backgrounding can affect timers. Record protocol deviations separately without identifying participants. Results apply only to the frozen packets and this controlled comparison. No claims about actual user outcomes until collected.
