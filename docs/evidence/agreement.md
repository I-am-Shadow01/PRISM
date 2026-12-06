# Tier label agreement (AI-assisted, not human gold)

- Annotators: `existing`, `gemma4-12b`, `prism-self-read`, `qwen3.5-9b`
- Items labelled by all: **104**
- Unanimous: **56** (53.8%)
- No strict majority: **13**
- Fleiss' kappa, all 4 raters, 104 items: **0.5596**
- Fleiss' kappa excluding the tuning target, 104 items: **0.5558**

The classifier's thresholds were tuned against `existing`, so the honest reference is **`prism-self-read`**, which was labelled after the tuning and from titles only.

## Pairwise agreement

| Pair | n | Agree | Rate |
| --- | --- | --- | --- |
| existing~gemma4-12b | 104 | 85 | 81.7% |
| existing~prism-self-read | 104 | 69 | 66.3% |
| existing~qwen3.5-9b | 104 | 77 | 74.0% |
| gemma4-12b~prism-self-read | 104 | 72 | 69.2% |
| gemma4-12b~qwen3.5-9b | 104 | 87 | 83.7% |
| prism-self-read~qwen3.5-9b | 104 | 73 | 70.2% |

## Tier distribution

| Annotator | A | B | C |
| --- | --- | --- | --- |
| existing | 48 | 46 | 10 |
| gemma4-12b | 36 | 55 | 13 |
| qwen3.5-9b | 33 | 62 | 9 |
| prism-self-read | 26 | 57 | 21 |
| silver majority | 31 | 51 | 9 |

## Production classifier vs prism-self-read (out-of-tuning reference)

n = 104, accuracy = **58.7%**

| truth \ pred | A | B | C | recall |
| --- | --- | --- | --- | --- |
| A | 25 | 1 | 0 | 96% |
| B | 25 | 32 | 0 | 56% |
| C | 11 | 6 | 4 | 19% |

## Production classifier vs silver majority

n = 91, accuracy = **64.8%**

| truth \ pred | A | B | C | recall |
| --- | --- | --- | --- | --- |
| A | 27 | 4 | 0 | 87% |
| B | 23 | 28 | 0 | 55% |
| C | 3 | 2 | 4 | 44% |

## Production classifier vs existing

n = 104, accuracy = **68.3%**

| truth \ pred | A | B | C | recall |
| --- | --- | --- | --- | --- |
| A | 39 | 9 | 0 | 81% |
| B | 18 | 28 | 0 | 61% |
| C | 4 | 2 | 4 | 40% |

## Production classifier vs gemma4-12b

n = 104, accuracy = **57.7%**

| truth \ pred | A | B | C | recall |
| --- | --- | --- | --- | --- |
| A | 29 | 7 | 0 | 81% |
| B | 28 | 27 | 0 | 49% |
| C | 4 | 5 | 4 | 31% |

## Production classifier vs qwen3.5-9b

n = 104, accuracy = **63.5%**

| truth \ pred | A | B | C | recall |
| --- | --- | --- | --- | --- |
| A | 29 | 4 | 0 | 88% |
| B | 29 | 33 | 0 | 53% |
| C | 3 | 2 | 4 | 44% |

## What this does and does not show

- It shows how far three independent AI annotators agree on the same 104 headlines.
- It does **not** establish human ground truth. A high score against one annotator is agreement with that model, not correctness.
- The unanimous rate is a ceiling for any accuracy figure computed on this data: where annotators split, no prediction can be scored as simply right or wrong.
