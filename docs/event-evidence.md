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
