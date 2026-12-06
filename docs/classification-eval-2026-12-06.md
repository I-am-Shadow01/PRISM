# Classification evaluation — 2026-12-06

What was asked: raise tier-classification accuracy above 95%.

What the measurements show: **95% is not a reachable number on the data that
exists.** The three-way A/B/C task has an agreement ceiling of about 70% among
three independent AI annotators, and the shipped classifier sits at that ceiling.
This document reports the measurements, explains why the ceiling is where it is,
and states what would actually be needed to claim 95%.

Reproduce with:

```
python -X utf8 label_agreement.py --json docs/evidence/agreement.json \
                                  --markdown docs/evidence/agreement.md
```

## What is being measured

104 headlines from `data/baseline-events.json`. Three independent labellers:

| Labeller | Kind | A | B | C |
| --- | --- | --- | --- | --- |
| `existing` | AI-assisted, used to tune the shipped classifier | 48 | 46 | 10 |
| `gemma4-12b` | Local LLM, Gemma 4 12B, temperature 0 | 36 | 55 | 13 |
| `qwen3.5-9b` | Local LLM, Qwen 3.5 9B, temperature 0 | 33 | 62 | 9 |

**None of these is human ground truth.** There are zero human-labelled items in
this project. Every figure below is agreement between AI annotators.

## Result 1 — the annotators disagree on 30% of headlines

| Measure | Value |
| --- | --- |
| All three agree | 73 / 104 (70.2%) |
| Three-way split, no majority | 1 |
| Fleiss' kappa (3 raters, 104 items) | **0.649** |

Pairwise agreement:

| Pair | Agreement |
| --- | --- |
| existing ~ gemma4-12b | 81.7% |
| existing ~ qwen3.5-9b | 74.0% |
| gemma4-12b ~ qwen3.5-9b | 83.7% |

κ = 0.649 is "substantial" agreement, not near-perfect. Two capable models reading
the same headline reach different tiers roughly one time in six.

The disagreement is structured, and it is almost entirely the A/B boundary:
Gemma and Qwen agree on C items far more reliably than on whether an item carries
a concrete public consequence. That is a definition problem, not a model problem.

## Result 2 — the shipped classifier sits at the ceiling, not above it

Against the silver majority (majority of the three, 103 items with a majority):

| Truth \ predicted | A | B | C | Recall |
| --- | --- | --- | --- | --- |
| A (36) | 30 | 6 | 0 | **83%** |
| B (56) | 26 | 30 | 0 | 54% |
| C (11) | 4 | 3 | 4 | 36% |

**Accuracy 62.1%.** Against each annotator individually: 68.3% (existing), 57.7%
(Gemma), 63.5% (Qwen).

Two things matter more than the headline number:

- **A→C suppression is zero.** In every comparison, against every annotator, no
  public-impact item was ever demoted to gossip. The classifier's errors are
  over-inclusion — it promotes B items to A — never under-inclusion of A. For a
  brief that must not hide a warning, that is the correct failure direction.
- **The B/C boundary is barely learned.** B recall 54%, C recall 36%. The
  classifier is, in effect, an A-detector with a weak fallback.

## Result 3 — baselines and alternatives, all measured

| Approach | Accuracy vs silver | Note |
| --- | --- | --- |
| Always predict B | 54.4% | The trivial baseline |
| Shipped prototype classifier | 62.1% | What is deployed |
| Prototype thresholds, tuned by 5-fold CV | 61.2% | Tuning does not help |
| kNN on E5 embeddings (leave-one-out) | **70.9%** | Best measured |
| Binary A-vs-rest, tuned, 5-fold CV | 73.8% | Base rate 65.0% |
| Binary C-vs-rest, tuned, 5-fold CV | 92.2% | Base rate 89.3% |

Two readings:

1. The 70.9% kNN figure is essentially the 70.2% unanimity rate. **The classifier
   has reached the label ceiling.** Further modelling effort cannot move the
   number, because the remaining 30% is annotator disagreement rather than error.
2. The binary decompositions look strong only because the classes are imbalanced.
   C-vs-rest at 92.2% against an 89.3% base rate is +3 points. Collapsing the task
   does not create accuracy.

The earlier development figure of ~71% (macro-F1 0.6486 against `existing`) was
in-sample: those thresholds were selected on the same 104 labels. Cross-validation
returns it to 61–62%. The higher number should not be quoted.

## Why 95% cannot be claimed

Three independent reasons, any one of which is sufficient:

1. **No gold labels.** Accuracy is defined against a reference. The only references
   available are AI annotators that disagree with each other on 30% of items, so
   "95% accurate" has no referent.
2. **The ceiling is ~70%.** Where annotators split, no prediction can be scored as
   simply right or wrong. A classifier cannot exceed the agreement of the labels it
   is scored against.
3. **The taxonomy is under-specified.** "Clear public consequence" is a judgement
   call. Gemma and Qwen apply it differently, and the shipped prototypes encode a
   third reading.

A 95% figure would require roughly 1,000 human-labelled items with two independent
reviewers and adjudication, a rubric with countable decision rules rather than
adjectives, and a held-out split frozen before any tuning.

## What is defensibly claimed today

These hold across every comparison above and are safe to state:

- **Zero A→C suppression.** No public-impact item was demoted to gossip in any
  measurement.
- **A recall 83%** against the silver majority; 81–88% against each annotator.
- **Latency**: full build of 26 articles into 17 events takes ~1.7 s on CPU.
- **Cost**: zero paid inference; all labelling ran on local models.

These do not hold and must not be stated:

- Any accuracy figure above ~71%.
- Any comparison to human judgement.
- Any claim that the classifier understands the news rather than matching
  character n-grams and embeddings against hand-written prototypes.

## The next experiment worth running

The disagreement is concentrated on A/B, and the rubric uses adjectives where it
needs tests. A tightened rubric would replace "clear public consequence" with
countable rules — does the item change what an ordinary person outside the story
must do, avoid, pay, or know to stay safe — plus explicit tie-breaks for single
arrests, forecasts, and celebrity news.

If three annotators using that rubric agree materially better than 70%, the rubric
was the problem and the ceiling rises. If they do not, the labels are intrinsically
noisy at this granularity and the product should present tiers as a ranking signal
rather than a verdict. Either outcome is worth knowing, and neither requires a
human panel to measure.
