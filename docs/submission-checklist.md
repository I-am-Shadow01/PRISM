# Submission checklist — 2026-12-05

Based on the verified guidebook (`docs/competition-verified-2026-12-05.md`).
Do not tick an item that is not actually done. Hand-in is Thu 10 Dec 18:00 ICT
(timezone inferred; no timezone printed on the official page).

## Organizer and eligibility

- [ ] **Confirm PRISM holds a paid seat and team roster** on the participant page
      (login-walled; registration closed 4 Dec 23:59). This is the first blocker.
- [ ] Confirm the element is set to **Aether** (switchable until 10 Dec 18:00).
- [ ] Every paid teammate completed the start questionnaire; under-20 parent
      sign-off recorded.
- [ ] Confirm the 6 Dec 23:59 team-change cutoff is no longer needed.
- [ ] Book **≥2 mentor talks** for 6–9 Dec (team voice room, no DMs); this also
      makes the 8 Dec qualifier attendance optional.
- [ ] Attend the **Aether Q&A Tue 8 Dec 19:00–20:00** (Google Meet, no booking).
- [ ] Optional: additional mentor Q&A **Tue 9 Dec 17:00–18:00** (Google Meet,
      no booking), confirmed on the guidebook 2026-12-06.
- [ ] Ask about unpublished IP, pre-existing-code and minor media-consent rules.

## Product and rubric evidence

- [ ] One target customer in one sentence (currently a hypothesis in
      `docs/pitch-video-qa.md`; must be confirmed or replaced by real interviews).
- [ ] ≤3 core visible features: finite attention budget, explainable
      evidence/ranking, delta/alert freshness.
- [ ] A judge can open a link and complete the core task unaided. Local loopback
      is not judge-accessible; a public link needs explicit authorization and
      lawful sources. **Blocked on both.**
- [ ] Four-week plan written (`docs/four-week-plan.md`: who, what, when,
      decision gates). Required by the 25% criterion.
- [ ] ≥3 non-team target users actually try the product, with date, place, action,
      exact words and a concrete before → after change. **Currently 0.**
      Recruitment/consent/logging kit: `docs/recruitment-kit.md`; per-session
      sheet: `docs/tester-session-sheet-th.md`.
- [ ] ≥1 user operates the product on camera with recorded consent. **Currently 0.**
- [ ] Real-user evidence separated from AI-assisted labels and software tests
      (`docs/claim-ledger.md`).
- [ ] Source licensing decision recorded for everything the judge-accessible demo
      serves. A release-cleared demo path exists (`sources.demo.json`: Thai/English
      Wikipedia CC BY-SA 4.0 + TMD open data G0), but media RSS and TMD CAP RSS
      remain uncleared and are excluded. **Public deployment still blocked.**
- [ ] Mobile demo task verified: 3-minute budget → grouped card → provenance.
      `demo_test.py` passes on the release-cleared demo; `docs/demo-release-cleared.md`.

## Video and hand-in

- [ ] Record a clip **≤3 minutes**: problem, live demo, what changed, next steps.
      Thai script and timing: `docs/video-script-th.md`; slides:
      `docs/video-slides.html`; English timing draft: `docs/pitch-video-qa.md`.
- [ ] Host the video at a link that works logged out.
- [ ] Write the short description using `docs/submission-copy.md`; paste the video
      link and description into the team's web hand-in before **Thu 10 Dec 18:00**.
- [ ] Verify the exact hand-in fields, video visibility and length enforcement
      (login-walled; not publicly verifiable).
- [ ] Obtain explicit human authorization before public deployment and before
      formal submission.

## Reproducibility and honesty

- [ ] Private repo committed, tests green, no secrets.
- [ ] `python -m unittest` → 43/43 OK.
- [ ] `python browser_test.py` → desktop and mobile pass on current data,
      including accessibility labels and keyboard budget selection. Bounded
      results: `docs/accessibility-2026-12-06.md`.
- [ ] `python demo_test.py` → release-cleared demo: all sources licensed, 3-minute
      brief ≤180 s, citation resolves, grouped event, gzip static/API round-trip,
      slow load, refresh failure, and browser-visible outage with real check age.
      Report: `docs/evidence/demo-test-2026-12-06.json`.
- [ ] `python mobile_timing.py --runs 3` → same-snapshot before/after under
      400 kbps/400 ms; current record: 4.05× time, 8× API bytes
      (`docs/mobile-timing-2026-12-06.md`). 100× not claimed.
- [ ] `python research_study_test.py` → 4 sequences / 8 rounds on the synthetic
      fixture (software check only, not participants).
- [ ] `python benchmark.py` → reproducible latency/ranking-proxy output.
- [ ] Claim ledger: development benchmark vs human evidence separated; no
      fabricated participants, quotes, metrics or testimonials.
- [ ] Limitations slide: 0 participants, no human gold, no held-out result yet,
      headline-only, no fact-checking, no CAP signature validation, quadratic
      grouping, demo has only one same-publisher multi-report event.

## Current blockers (honest)

1. Registration/seat state cannot be verified from outside the login wall.
2. No public deployment authorization; a judge-openable link is still required
   for full product marks.
3. Media feed reuse terms unresolved; the release-cleared demo now uses
   Wikipedia timelines and TMD open data only, but general-news coverage is not
   cleared.
4. 0 real users tested; the 30% and 10% rubric evidence is not yet earned.
5. No held-out human evaluation; earliest eligible cohort is 2026-12-09 ICT,
   one day before hand-in, so it is not expected before submission.
