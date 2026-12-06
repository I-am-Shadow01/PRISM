# Tier label agreement (AI-assisted, not human gold)

- Items with all three labels: **104**
- Unanimous: **73** (70.2%)
- Three-way split (no majority): **1**
- Fleiss' kappa over 104 fully-labelled items: **0.6494**

## Pairwise agreement

| Pair | n | Agree | Rate |
| --- | --- | --- | --- |
| existing~gemma4-12b | 104 | 85 | 81.7% |
| existing~qwen3.5-9b | 104 | 77 | 74.0% |
| gemma4-12b~qwen3.5-9b | 104 | 87 | 83.7% |

## Tier distribution

| Annotator | A | B | C |
| --- | --- | --- | --- |
| existing | 48 | 46 | 10 |
| gemma4-12b | 36 | 55 | 13 |
| qwen3.5-9b | 33 | 62 | 9 |
| silver majority | 36 | 56 | 11 |

## Production classifier vs silver majority

n = 103, accuracy = **62.1%**

| truth \ pred | A | B | C | recall |
| --- | --- | --- | --- | --- |
| A | 30 | 6 | 0 | 83% |
| B | 26 | 30 | 0 | 54% |
| C | 4 | 3 | 4 | 36% |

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
