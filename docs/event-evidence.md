# What PRISM checks beyond a headline

- Earthquake cards compare releases that match in origin time and coordinates.
  Compare magnitude within each explicitly named scale; show depth, coordinates,
  time and original links per report. Shared contributors are disclosed, and
  separate measurement or a disaster impact is never inferred.
- TMD warning cards present the issuance/effective/expiry timeline when the
  original structured feed supplies it. Ingestion time is not issuance time.
- The dated Meta case study follows a live Thai headline to its original
  statement and to the Australian regulator. It separates reported units,
  rule scope, and what the sources do not establish. It is an editorial check,
  not a claim that PRISM automatically checked unrelated headlines.
- Generic stories remain leads until more evidence is available. Source counts
  are not a substitute for evidence about a specific claim.

Verify: build a fresh release-cleared demo with the documented pipeline, run
python -m unittest, then python evidence_flow_test.py. To test a release,
run the browser test with --base set to the published site.

## Automated primary-source lookups
During the Blognone feed refresh, PRISM recognizes the narrow claim type
“Meta's Australian under-16 account restrictions” and reads Meta's official
newsroom RSS at most once per run, never arbitrary article links. A narrowly
matched report must share the topic, appear within four days, provide a cutoff
date, and include an account-count table with a consistent total. Different
rounding is shown as two attributed estimates, not labelled misinformation.
A missing, malformed, or ambiguous report does not produce verified figures.
The comparison is about what the company reported, not independent validation.
A dated case-study page remains as an editorial archive, separate from the
automated comparison. The government rule is linked as background, not as
proof of the company numbers. The published snapshot contains only numbers,
dates, attribution and the primary URL, not the report text. No user input
is sent to any outside service; no paid API or keys are required.

The online smoke test can require an actual computed check in the current
snapshot: python evidence_flow_test.py --base SITE --require-original.

The SQLite adapter checks version/date against the official versioned release note.
For a headline about the last human-written version it additionally checks the
dated SQLite project announcement. It only shows that statement if the version
matches and the announcement date lies between release and headline dates.
The statement is attributed to SQLite and not treated as an independent code
audit. If it is unavailable or ambiguous, only the release date is shown.
The YouTube adapter checks the announcement in the original policy section. It
reports exclusion of fully AI tracks from subscription payouts during a rollout,
not a ban on all monetization or on partly AI-assisted tracks.
The comparison desk starts from these scoped checks and reports the full
snapshot denominator, including stories for which there is no checked record.

## Benchmark against the person's real alternatives
Recruit at least three consenting target users outside the team. Use matched
news items (account versus person, what the release-date source actually proves,
two near-identical earthquake records, and a story with no supported check).
Rotate which story each participant sees with PRISM, Google Lens/Circle to
Search, and ChatGPT or Gemini with web search. Start on the same headline and
device; cap each attempt at 90 seconds. Record elapsed time to a correct
claim-and-source answer, whether the answer overclaims what the link supports,
and number of handoffs to another app. Score incomplete attempts at the cap,
not as quick wins. Count unsupported cases in coverage. PRISM should be at
least 30% faster at comparable or better evidence accuracy before claiming
a win on these tasks; do not generalize to arbitrary searches or image checks.
No human benchmark results yet.

## Scheduled verification and history
Each scheduled refresh runs the claim adapters against fresh upstream inputs,
builds a coverage tally, and reads the previous release ledger from the last
published GitHub Pages commit. The next snapshot, desk and archive go live
together; the workflow does not need a conversation, operator prompt, keys for
the evidence sources, or the owner's computer. Vercel mirrors the same
artifacts using its existing deploy credential. The cron is every 30 minutes;
GitHub can delay a scheduled run.

The archive keeps up to 96 supported evidence entries, up to four earlier
changed versions for each, for up to 30 days after the last observation. It
keeps a stable link for an archived check inside that window. A repeated exact
result updates the last-seen time, not the revision list. A failed attempt
leaves the old proof visible only as historical evidence. Revocation of the
source approval removes its archived proof. Failed history loads prevent
publication rather than silently discarding prior evidence. No full report
text appears in the archive.

This is fully scheduled for eligible claims, not an unrestricted verifier.
Every event is included in the coverage denominator. No adapter, ambiguous
match, or source failure does not mean false.

## Run the comparative pilot
Use the public test page, evidence-test.html. Run four consenting adult target
readers, one per assignment group 1–4 (or multiples of all four). Each uses
each method once; the rotated groups balance which tool gets each story and
which story/tool is first. Use familiar devices with all four methods available
before starting. For Lens, use a screenshot of the headline / Circle to
Search; for ChatGPT and Gemini enable web search and give them the same task.
Avoid coaching or re-running after seeing the references.

Only an accepted answer with a correct direct primary URL within 90 seconds
is complete. A wrong, late, or unsourced result is scored at 90 seconds. The
local JSON export contains outcomes and duration, not URL or query text.
Run python score_evidence_test.py with the volunteered JSON files. The pilot
gate requires balanced groups, no fewer correct sourced answers than each
baseline, and a median at least 30% lower than each baseline. Even a passing
four-person pilot is not general proof and must be repeated on new stories.
No volunteer results are bundled or simulated as field evidence.
