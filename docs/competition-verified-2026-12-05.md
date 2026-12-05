# Official rules verification — 2026-12-05

Verified 2026-12-05 (Sat) by direct HTTP fetch of the public organizer pages. No login-walled
page, participant account, Discord channel or submission form was accessed. This file only
records what the organizer publishes; nothing here is a claimed PRISM result.

Sources (all HTTP 200 unless noted):
- **G** — https://www.passionseed.org/hackathon/elemental/guidebook (open to anyone, no sign-in)
- **L** — https://www.passionseed.org/hackathon/elemental (landing/registration page)
- **P** — https://www.passionseed.org/hackathon/elemental/problems (problem board)
- **M** — https://www.passionseed.org/hackathon/elemental/mentors (Q&A + mentor booking)
- **B-PL** — https://brain.passionseed.org/product-log (organizer public build log)
- **B-DL** — https://brain.passionseed.org/decisions/log (organizer public decision log)
- **H** — https://www.passionseed.org/hackathon/elemental/home → login wall ("เข้าด้วย Discord")

Status key: **CONFIRMED** = matches our docs; **CHANGED** = our docs are now wrong; **SILENT** =
official page says nothing; **UNVERIFIABLE** = needs login/Discord/organizer.

Re-checked 2026-12-06: the guidebook still shows the 10 Dec 18:00 hand-in, the
35/30/25/10 weights and the ≤3-minute video. No rule change was detected. One
additional mentor Q&A is now listed (row 14b).

## 1. Core rules

| # | Rule | Status | Src | What the page actually says |
|---|---|---|---|---|
| 1 | Deadline | **CONFIRMED** | G, L | "พฤ. 10 ธ.ค. 18:00 ส่งผลงาน" / "ส่งภายใน พฤ. 10 ธ.ค. 18:00". No timezone printed; Asia/Bangkok (UTC+7) implied by the Thai-only event and 23:59 registration times on L. |
| 2 | Track | **CONFIRMED** | G, P | 5 elements; "ตอนส่งผลงาน ให้ทีมเลือก 1 ธาตุ" — team picks **one** element at hand-in, work is judged by that element's specialists. Aether = "AI โซเชียล และเทคที่ทำร้ายเราแบบไม่รู้ตัว" (endless-scroll apps, fake news/AI clips, deepfakes, AI energy). |
| 3 | Aether problem owner | **CONFIRMED** | G, P | พันธุ์ทิพา สุขสิริสรณ์ (พี่พา), Psyche Integration. P also allows "ปัญหาอื่นในธาตุเดียวกันก็ได้" and "รวมหลายธาตุก็ได้". |
| 4 | Weights | **CONFIRMED exactly** | G | 35 working product / 30 evidence from real people / 25 understanding the problem / 10 presentation. Scored 1–5, "คะแนน 2 และ 4 อยู่ระหว่างกลาง"; "ติ๊กครบ ไม่ได้แปลว่าได้ 5". |
| 5 | 35% full score | **CONFIRMED** | G | 5 = "กรรมการเปิดลิงก์ แล้วทำงานหลักได้เอง ฟีเจอร์ไม่เกิน 3 อย่าง ผู้ใช้จริงทำได้เอง และอยากใช้ต่อ". 1 = idea/mockup/features nobody asked for. So ≤3 features and independent judge task completion are official, not our guess. |
| 6 | 30% full score | **CONFIRMED** | G | "สัมภาษณ์และให้คนนอกทีมอย่างน้อย 3 คนลองใช้ บอกได้ว่าเขาพูดอะไร และผลงานช่วยเขาได้จริงไหม". 5 = "คนที่ใช่เสียเวลาหรือเงินกับวิธีแก้ขัดอยู่แล้ว และเห็นก่อน–หลังชัด: ก่อนเป็น X ผู้ใช้บอก Y ตอนนี้เป็น Z". 3 = changed something but cannot trace it to a specific person's words. 1 = vague, no time/place/action. |
| 7 | 25% full score | **CONFIRMED** | G | "ลูกค้า 1 กลุ่ม งานที่เขาทำ ความเจ็บปวด และวิธีแก้ขัดวันนี้ ในประโยคเดียว พร้อมแผน 4 สัปดาห์". Also asks who hits it, how often, why nobody solved it. 3 = clear sentence but customer group too broad, or no next step. |
| 8 | 10% full score | **CONFIRMED** | G | "ปัญหา สาธิต สิ่งที่เปลี่ยน และขั้นต่อไป ชัดใน 3 นาที ผู้ใช้อย่างน้อย 1 คนลงมือทำจริง". |
| 9 | Video | **CONFIRMED (in substance)** | G | "ส่งเป็นคลิป ไม่เกิน 3 นาที". The guidebook **only** says a clip ≤3 min; "real user operating" is not a video rule verbatim — it follows from the 10% 5-point line above. |
| 10 | Eligibility | **CONFIRMED** | L, G | ม.3–ม.6, nationwide, team of 2–5 (G header says "≤5 คนต่อทีม"; L says "ทีมละ 2–5 คน"). Solo entry allowed, organizer matches a team. Under 20 requires parent consent at sign-up (name + phone); school name only, no ID copy. |
| 11 | Registration | **CONFIRMED — and now closed** | L, P | "ปิดรับสมัคร 4 ธ.ค. 23:59"; page currently shows **"ปิดรับสมัครแล้ว"** and "129 ทีมกำลังแข่งอยู่ตอนนี้". Fee ฿149/person (solo ฿199), seat confirmed only after slip verification, **no refunds**. |
| 12 | Team changes | **CHANGED (new info)** | B-PL 2026-12-05 | Teams can still add/leave/rename teammates **until Sun 6 Dec 23:59**. Element can be picked or switched until hand-in 10 Dec 18:00. |
| 13 | Mentor talks | **CONFIRMED** | G, M | Target "อย่างน้อย 2 ครั้งต่อทีม", 30 min, whole team, **team voice room in Discord only, no private DMs**. Auto-booking is open for **6–9 Dec** and needs the participant login. |
| 14 | Aether Q&A | **CONFIRMED** | G, M | **Tue 8 Dec 19:00–20:00**, พี่พา, Google Meet, **no booking**, any team can join; guests admitted from a waiting room. M also lists the link as login-only. |
| 14b | Additional mentor Q&A | **NEW (2026-12-06)** | G | **Tue 9 Dec 17:00–18:00**, รศ.ดร.วราภรณ์ บุญเชียง (คณะสาธารณสุขศาสตร์ มช.), Google Meet, no booking, any team. Optional; the 8 Dec Aether session is the element-specific one. |
| 15 | Qualifier | **CONFIRMED (venue conflict, see D5)** | G | Tue 8 Dec 19:00–21:00, 10 min/team, 20 teams go to Demo Day. G says **onsite at CSII, Chulalongkorn**; explicitly "ทีมที่ได้คุยกับเมนเตอร์แล้ว ไม่จำเป็นต้องมา" — a completed mentor talk exempts the team. |
| 16 | Judging / Demo Day | **CONFIRMED** | G | Judging Fri 11 Dec (online, per L); Demo Day Sat 12 Dec 13:00–17:00 at CSII, invited teams only; results announced there. All submitters get a certificate. |
| 17 | Awards | **CONFIRMED** | G, L | G total value ฿48,000 (includes in-kind). 1st = ฿7,000 cash + ฿3,000 Claude credit + Request for Winners; 2nd ฿3,000 + ฿2,500 credit; 3rd ฿2,000 credit; each element winner ฿500 credit. L headline "รางวัลรวม 20,000 บาท" is cash+credit only. |
| 18 | Submission channel | **CONFIRMED (workflow)** | G, B-DL 2026-11-30, B-PL 2026-12-01 | Web hand-in, **one per team**, gated until every paid member finished the start questionnaire and (if under 20) the parent email sign-off. Fields described in the logs: **a video link and a short description** on the participant's own page. |
| 19 | Repo / source code | **SILENT — likely not required** | G, L, P, M | Zero occurrences of repo, git, code, open source, public/private, licence or IP on the guidebook. Nothing asks for a repository or code access. |
| 20 | Public deployment | **SILENT but implied** | G | No hosting rule, no deployment requirement, no URL visibility rule. However 35%/5 requires "กรรมการเปิดลิงก์ แล้วทำงานหลักได้เอง", so a link judges can open and complete the core task on is needed for full marks. Local loopback only is not judge-accessible. |
| 21 | IP / licensing / pre-existing code | **UNVERIFIABLE** | — | Not published anywhere public. Must be asked in Discord (#ถามคำถาม-mentor) or via LINE @passionseed. |
| 22 | Research participation | **CONFIRMED optional** | B-DL 2026-11-30, B-PL 2026-12-01 | Questionnaire + research consent is separate from competing; declining changes nothing and does not gate hand-in. Do not treat a research "no" as a problem. |

## 2. Discrepancies vs our docs

- **D1 — "private submission" is not a documented requirement.** AGENTS.md and
  `docs/competition.md` ask to "verify the private submission". The guidebook describes no repo
  submission at all (video link + short description only). Downgrade this to an open question;
  do not build a repo-access plan on an unverified assumption.
- **D2 — pitching workshop date.** `docs/competition-research.md` recorded G at 7 Dec vs L at
  6 Dec. Both now say **Mon 7 Dec 19:00** (DooDee Future). Resolved in G's favour; the earlier
  6 Dec entry is gone.
- **D3 — evidence wording.** Our docs say "3 non-team people interviewed/tested". G says ≥3
  people outside the team **try the product** and that the organizer wants "คนที่ใช่" — people
  already losing time or money to a workaround. Interviews alone reach 3/5, not 5/5.
- **D4 — video phrasing.** "3-minute video showing a real user operating the product" is our
  inference. G's literal requirement is a ≤3 min clip; the real-user-on-camera expectation comes
  from the 10% 5-point descriptor ("ผู้ใช้อย่างน้อย 1 คนลงมือทำจริง"). Say that, not "the rules
  require footage of a user".
- **D5 — qualifier venue conflict inside official pages.** G says onsite at CSII; L's schedule
  row still says "8 ธ.ค. 19:00 รอบคัดเลือก ถึง 21:00 Discord". Also B-DL (2026-11-30, stale)
  says Demo Day longlist invitations go out Mon 7 Dec, i.e. before the 8 Dec qualifier. Ask.
- **D6 — "5 days" vs 9-day schedule.** G header says "5 วัน 4–10 ธ.ค." while its own section is
  "The nine days" ending 12 Dec. Cosmetic; 10 Dec 18:00 and 12 Dec Demo Day are unambiguous.
- **D7 — team size.** G says "≤5 คนต่อทีม" (no minimum), L says 2–5. Immaterial now that
  registration is closed, but do not quote "2–5" as the guidebook's rule.
- **D8 — no timezone printed.** "18:00" has no ICT label. Our docs assert ICT. Reasonable and
  consistent, but if the hand-in form renders a clock, trust the form.

## 3. Blockers and unknowns

1. **Registration state unknown and unverifiable from outside.** Sign-up closed 4 Dec 23:59;
   H is behind Discord/email login. We cannot confirm from public pages that PRISM holds a paid
   seat, which element the team registered under, or that every teammate's questionnaire and
   parent sign-off are complete. Hand-in is blocked until all are done. Check H, then Discord.
2. **Submission form fields unverified.** Only the organizer logs describe them. Confirm the
   exact fields, video hosting/visibility, length limit enforcement and whether a product URL is
   a separate field.
3. **Source licensing for a public demo.** Guidebook imposes no licensing rule, but a
   judge-openable URL still needs lawful source use; `docs/source-audit.md` reports no new
   release-cleared source (TMD policy noted). This is our blocker, not the organizer's.
4. **IP, pre-existing code, and minor-participant media consent** are all unpublished. Ask
   before filming or publishing any participant.
5. **No public deployment authorization yet.** Per AGENTS.md, publishing requires explicit
   approval; nothing in the rules forces it, but 35%/5 effectively needs an openable link.

## 4. Submission checklist (do not tick what is not done)

- [ ] Confirm paid seat + team roster on H; element set to **Aether** (switchable until 10 Dec 18:00)
- [ ] Every paid teammate: start questionnaire done; under-20 parent sign-off recorded
- [ ] Confirm 6 Dec 23:59 team-change cutoff is no longer needed (or use it now)
- [ ] Book ≥2 mentor talks for 6–9 Dec (team voice room; no DMs); keeps qualifier attendance optional
- [ ] Attend Aether Q&A Tue 8 Dec 19:00–20:00; bring concrete usage patterns and the honest limits
- [ ] One target customer written as one sentence: who, their job, the pain, today's workaround
- [ ] ≥3 non-team target users actually try the product; each entry has date, place, what they did,
      what they said, and the before → after change it caused (X → Y → Z)
- [ ] ≥1 of those users operates the product on camera, with recorded consent
- [ ] Product link opens for a stranger and the core task is completable unaided, ≤3 visible features
- [ ] Four-week plan written (who, what, when) — required by the 25% criterion
- [ ] Video recorded ≤3 min: problem, live demo, what changed, next steps; rehearsed to <175 s
- [ ] Video hosted at a link that works logged-out; short description written; both pasted into the
      web hand-in as a team before **Thu 10 Dec 18:00**
- [ ] Claim ledger honest: dev benchmark vs user evidence separated; no fabricated participants,
      quotes, metrics or testimonials; AI-assisted labels labelled as such
- [ ] Source licensing decision recorded for whatever the judge-accessible demo serves
- [ ] Private repo state committed and reproducible; secrets absent; tests green
- [ ] Explicit human authorization before any public deployment or formal hand-in

## 5. Four-week plan skeleton (the rubric's post-hackathon plan — empty of results)

Week 1 (11–17 Dec): confirm which of the 3 features survived contact with users; interview 3–5
more people in the same target group about behaviour, not opinions; fix the single highest-cost
friction found; measure the same task again. Gate: a measurable before/after on one task.

Week 2 (18–24 Dec): source legality and coverage — written permission or a lawful alternative for
every feed the demo serves; add at least one independent primary source; measure freshness and
duplicate/syndication rate. Gate: every served source has a recorded basis for use.

Week 3 (25–31 Dec): evaluation — freeze a date-disjoint held-out set, two blind reviewers,
adjudication; compare chronological / lexical / semantic / greedy / budget ranking on
macro-F1, A-recall, false suppression, clustering P/R/F1, NDCG, latency percentiles. Gate: one
pre-registered table with denominators and limitations.

Week 4 (1–7 Jan): accessibility and honest reporting — mobile + Thai typography pass, real browser
E2E, corrupted-cache/concurrency/XSS adversarial tests, cost model, publish limitations and the
negative results. Gate: a reviewer can reproduce the build and the numbers from the repo alone.

Not in the plan because unproven: any claim of superiority over Go Brief / Ground News / KHAO /
KhaoHub, any population-level significance claim from a small sample, any "truth detection" claim.
