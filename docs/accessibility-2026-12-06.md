# Accessibility smoke check — 2026-12-06

This is a bounded check of the local prototype, not a WCAG conformance audit and
not a screen-reader test with disabled users. It records what was measured so the
submission does not overclaim accessibility.

## Automated browser checks

`python browser_test.py` runs desktop 1440×900 and mobile 390×844 and asserts:

- `<html lang="th">` and exactly one `h1`;
- every button and link has a non-empty accessible name;
- every input/select/textarea has a label or `aria-label`/`aria-labelledby`;
- every image has an `alt` attribute (the current page uses no `<img>`);
- no page errors and no horizontal overflow;
- keyboard focus + Enter on a budget button changes the active budget.

Result: both viewports pass with zero accessibility issues. The script also opens
the evidence panel, C/all/delta tabs, search, read-to-delta and two study rounds.
This is automation, not human participant data.

## Static color-contrast check

Computed with the WCAG relative-luminance formula for the declared CSS pairs.
Small text is compared against the 4.5:1 AA threshold.

| Surface | Foreground | Background | Ratio | Result |
|---|---|---:|---:|---|
| Body text | `#17292b` | `#f5f5ef` | 13.82 | AA |
| Quiet text (page) | `#58706b` | `#f5f5ef` | 4.86 | AA |
| Quiet text (header) | `#58706b` | `#fbfcf8` | 5.17 | AA |
| Lead paragraph | `#4a625c` | `#f5f5ef` | 6.01 | AA |
| Budget body | `#c9e0d5` | `#193b36` | 8.78 | AA |
| Budget eyebrow | `#bce9c8` | `#193b36` | 9.08 | AA |
| Metric label | `#51675e` | `#ffffff` | 6.08 | AA |
| Method notice | `#5a6e64` | `#f5f5ef` | 4.99 | AA |
| Card body | `#5c6b61` | `#ffffff` | 5.63 | AA |
| Tier C label | `#745d3d` | `#ffffff` | 6.22 | AA |
| Stale/status label | `#945719` | `#ffffff` | 5.77 | AA |
| Category tag | `#405b4e` | `#edf2ec` | 6.55 | AA |
| Alert text | `#704b15` | `#fff1d9` | 6.96 | AA |
| Active budget button | `#143c30` | `#bce9c8` | 9.09 | AA |
| Footer | `#5c6b61` | `#f5f5ef` | 5.14 | AA |

## Not measured

- No NVDA/VoiceOver/TalkBack session, no disabled participants, no expert WCAG
  audit, no 200%/400% zoom or reflow test, no reduced-motion audit, no formal
  focus-order review beyond the budget control, and no automated axe-core scan.
- Thai text rendering depends on installed fonts; the CSS asks for
  `Noto Sans Thai`, then system fonts. Font loading was not independently
  verified on a clean machine.
- Contrast was checked for the declared pairs, not every possible browser
  rendering or user stylesheet.

Do not describe PRISM as "WCAG compliant" or "accessible" without qualification.
