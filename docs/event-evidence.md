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
