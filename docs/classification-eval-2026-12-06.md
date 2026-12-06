# Classification evaluation — 2026-12-06

What was asked: raise tier-classification accuracy above 95%.

What the measurements show: **95% is not reachable on the data that exists**, and
the reason is not model capacity. Four independent readers agree on only 53.8% of
104 headlines, so there is no reference against which a 95% figure could mean
anything.

This document reports the measurements honestly, including a held-out reading of
PRISM's own that was made *after* the classifier was tuned.

Reproduce:

```
python -X utf8 self_label.py            # writes data/labels-self.json
python -X utf8 label_agreement.py --json docs/evidence/agreement.json \
                                  --markdown docs/evidence/agreement.md
```

## What is being measured

104 headlines from `data/baseline-events.json`, four labellers:

| Labeller | Kind | A | B | C |
| --- | --- | --- | --- | --- |
| `existing` | AI-assisted, and the target the thresholds were tuned against | 48 | 46 | 10 |
| `gemma4-12b` | Local LLM, temperature 0 | 36 | 55 | 13 |
| `qwen3.5-9b` | Local LLM, temperature 0 | 33 | 62 | 9 |
| `prism-self-read` | Careful title-only read under a written rule, **after** tuning | 26 | 57 | 21 |

**None of these is human gold.** There are zero human-labelled items in this
project.

`prism-self-read` matters because it is the only labeller that was not available
when the thresholds were chosen. Measuring against `existing` is measuring the
tuning target, which is why the 68.3% figure that used to be quoted was
misleading.

## Result 1 — four readers agree on half the headlines

| Measure | Value |
| --- | --- |
| Unanimous, all four | 56 / 104 (53.8%) |
| No strict majority | 13 |
| Fleiss' kappa, four raters | **0.560** |
| Fleiss' kappa, excluding the tuning target | 0.556 |

Pairwise agreement spans 66–84%:

| Pair | Agreement |
| --- | --- |
| gemma4-12b ~ qwen3.5-9b | 83.7% |
| existing ~ gemma4-12b | 81.7% |
| existing ~ qwen3.5-9b | 74.0% |
| prism-self-read ~ qwen3.5-9b | 70.2% |
| gemma4-12b ~ prism-self-read | 69.2% |
| existing ~ prism-self-read | 66.3% |

The two LLM annotators agree most with each other and least with a careful
human-style rule-following read. That gap is the definition problem: "clear public
consequence" is a judgement, and the two models share a bias toward calling things
A that a stricter rule does not.

Tier distribution shows the same thing. The independent readers assign C to 13, 9
and 21 items respectively; `existing` assigns C to 10.

## Result 2 — the classifier against an out-of-tuning read

| Truth \ predicted | A | B | C | Recall |
| --- | --- | --- | --- | --- |
| A (26) | 25 | 1 | 0 | **96%** |
| B (57) | 25 | 32 | 0 | 56% |
| C (21) | 11 | 6 | 4 | **19%** |

**Accuracy 58.7%.** For reference, always predicting B scores 54.8% on this
reference, so the classifier adds about four points.

The error profile is the important part:

- **It does not miss warnings.** A recall 96%, and **A→C = 0**: no public-impact
  item was demoted to gossip, against any of the four readers.
- **It over-promotes noise.** 11 of 21 C items are labelled A. Promotional,
  celebrity and engagement content ("celebrity brand collaboration", "restaurant
  opening", "horoscope column") matches the A prototypes and lands in the brief.
- **The C boundary is barely learned.** C recall 19%. The classifier is effectively
  a two-class A-detector with a B fallback.

For a product whose promise is a *finite attention budget*, over-promotion is the
expensive failure: it spends the reader's three minutes on content they did not
need, while a missed warning costs them information they did.

## Result 3 — the A-recall trade-off, measured

Tuning the A/B threshold on the three other annotators (never on `prism-self-read`)
gives `tab = 0.025` instead of `0`:

| Setting | Accuracy vs silver-3 | Accuracy vs held-out read | A recall | C recall | A→C |
| --- | --- | --- | --- | --- | --- |
| Shipped (`tc .035`, `tab 0`) | 62.1% | **58.7%** | **96%** | 19% | 0 |
| Tuned on the other three (`tab .025`) | 70.9% | **69.2%** | **58%** | 19% | 0 |

The tuned setting genuinely generalises — it was never fitted to the held-out read,
and it gains 10.6 points there. But the gain comes almost entirely from pushing A
items down to B: **11 of 26 public-impact headlines lose their priority**. In a
four-card brief that is the difference between a flood warning appearing and not.

The shipped setting is therefore kept deliberately. It is not the more accurate
classifier; it is the one that fails in the safer direction. That choice is
recorded here so it is not mistaken for an oversight.

## Result 4 — what 95% would require

Three independent reasons the number cannot be produced today:

1. **No gold labels.** Accuracy needs a reference. The best available references
   disagree with each other on 46% of items.
2. **The ceiling is agreement, not 100%.** Where four readers split, no prediction
   can be scored as simply right or wrong.
3. **The taxonomy is under-specified.** The disagreement concentrates on A/B and on
   what counts as C, not on anything a better model would fix.

A 95% claim would need roughly 1,000 human-labelled items, two independent
reviewers plus adjudication, a rubric with countable decision rules, and a
held-out split frozen before any tuning.

## What is defensibly claimed

- **Zero A→C suppression** against every reader, every setting measured.
- **A recall 96%** against the independent read; 81–88% against the others.
- **Build latency** ~1.7 s for 26 articles into 17 events on CPU.
- **Cost**: zero paid inference; all labelling ran on local models.

These must not be claimed:

- Any accuracy figure above ~71%, or any figure without naming its reference.
- Any comparison to human judgement.
- That the classifier reduces noise — the measured C recall is 19%.

## The next experiment worth running

The bottleneck is C, and it is a prototype-coverage problem rather than a model
problem. C prototypes currently describe gossip, horoscopes and engagement bait;
they do not describe promotional, corporate-event or celebrity-merchandise content,
which is exactly what leaks into A.

Adding C prototypes for those categories is a targeted change that should raise C
recall without touching the A boundary. It needs a fresh held-out read afterwards,
because `prism-self-read` has now been used once and is no longer clean for this
purpose.

The second experiment is the rubric. Replacing "clear public consequence" with
countable tests, and giving explicit tie-breaks for single arrests, forecasts and
celebrity news, would tell us whether the 53.8% agreement is a definition failure
or an intrinsic ceiling.
