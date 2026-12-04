# PRISM — Thailand Intelligence

Private hackathon research prototype. Deadline 2026-12-10 18:00 ICT.
Python 3.11, local quantized multilingual E5 embeddings, no paid inference or API keys.

```
python -m pip install -r requirements.txt
python semantic.py --download
python -m unittest -v
python prism.py ingest
python serve.py
```

Open http://127.0.0.1:8769/. Snapshot and generated events are ignored by Git.
RSS metadata only: no full article storage, no automatic fact-checking or
generated summaries. Reading costs are provisional estimates (30–75 seconds
per card); they exclude reading linked articles. A/B/C uses similarity to
synthetic examples with a conservative margin before suppressing C. C is
hidden only in briefing and is always available in the full interface.
Event clustering combines multilingual embeddings and character n-grams
with complete-link and a 48-hour gate. Related suggestions are distinct
from merged events. Neither classification nor clustering verifies facts.
The source registry includes government CAP notices with expiry, source
freshness, and update/cancel checks. Do not rely on this prototype for safety decisions.
Optional refresh: `python serve.py --refresh-minutes 15`.
Study harness: http://127.0.0.1:8769/study.html (voluntary; local export only).
No public deployment until source reuse terms and competition requirements are checked.

## Next
- Annotate real Thai headlines with independent human reviewers; evaluate
  false suppression and clustering precision/recall on held-out events.
- Improve model using context beyond titles, compare keyword/chronological baselines.
- Review source licenses, add primary sources and freshness/correction tracking.
- Run a consented user study and blinded held-out evaluation.
- Check official Discord deliverables and prepare pitch, video, and submission.

## Validation

`python diagnostic.py` reproduces the local frozen development diagnostic
if data/baseline-events.json is available (intentionally not committed).
`python -m pip install playwright` and installed Chrome are needed for
`python browser_test.py`. Run it with the local server stopped.
See docs/validation.md and docs/competition.md for results, limitations,
rubric mapping and handoff.

