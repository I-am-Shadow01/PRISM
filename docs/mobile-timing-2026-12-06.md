# Mobile timing and the measured bottleneck — 2026-12-06

## Method

`mobile_timing.py` starts the local server against one snapshot, opens Chrome
(Playwright) at 390×844, and uses CDP `Network.emulateNetworkConditions` at
**400 kbps down / 400 ms RTT**. It measures time from navigation commit to the
first event card being visible. `Accept-Encoding: identity` reproduces the
pre-fix responses; `gzip` is the current response for API JSON **and** static
HTML/JS/CSS. Three runs per condition on the same data and machine. This is
emulation, not a physical phone or a real cellular network.

## Result — full private snapshot (303 events)

| Condition | Wire bytes for `/api/feed?minutes=3` | Runs (ms) | Median |
|---|---:|---|---:|
| Before: identity | 589,386 | 13,663; 13,690; 13,663 | **13,663 ms** |
| After: gzip | 73,680 | 3,390; 3,336; 3,345 | **3,345 ms** |

- API payload: **8.0× smaller**.
- First-card time: **4.08× faster** on the emulated profile.
- Raw artifact: `data/evidence/mobile-timing.json` (ignored by Git; reproduce
  with `python mobile_timing.py --runs 3`). A committed copy:
  `docs/evidence/mobile-timing-full-2026-12-06.json`.

## Result — release-cleared demo (14 events)

| Condition | Runs (ms) | Median |
|---|---:|---:|
| Before: identity | 3,418; 2,925; 2,925 | **2,925 ms** |
| After: gzip | 1,833; 1,848; 1,842 | **1,842 ms** |

1.59× faster. The demo API payload is already small, so static assets mattered:
HTML 3,714 → 1,534 bytes, `app.js` 12,702 → 4,373, `style.css` 7,177 → 2,199
(23,593 → 8,106 bytes, 2.9×). The remaining time is mostly the 400 ms RTT floor
and browser work. Unthrottled demo timings from the latest `demo_test.py` run:
first card 246 ms, switch to 3 minutes 276 ms, open provenance 218 ms; across
repeated runs these stay in the 185–398 ms range. Committed copy:
`docs/evidence/mobile-timing-demo-2026-12-06.json`.

## What changed

`serve.py` gzip-compresses API JSON and static text assets (`.html`, `.js`,
`.css`, `.svg`, `.json`, `.txt`) when the client advertises gzip. It adds
`Content-Encoding: gzip`, `Vary: Accept-Encoding` and keeps identity responses
byte-for-byte unchanged. It does not alter routing, data, ranking or links.
`demo_test.py` checks that `/`, `/app.js` and `/style.css` round-trip exactly and
that an identity request remains uncompressed.

## Why not 100×

The objective set 100× as a challenge target **only where a bottleneck could
plausibly reach it**. The pre-fix API cost is 589 KB of JSON: 8× is the
compression ceiling, and the remaining 3.3 s is dominated by round trips and
browser work, not bytes. Static text adds only a 2.9× payload reduction. Reaching
100× would require removing the request and render floor, which is not a payload
fix. The honest result is 4.08× user-visible time and 8× API bytes on the same
snapshot. No 100× claim is made.

## Caveats

- Three runs per condition; this is a smoke measurement, not a benchmark suite.
- The first demo identity run was slower (3,418 ms) than the next two (2,925 ms);
  the median is reported and the spread is visible in the table.
- Chrome CDP emulation is deterministic-ish but not a real handset, radio or
  carrier.
- The full snapshot includes media records that are not release-cleared; the
  timing result is a software measurement, not a claim that those records may be
  published.
- The demo is faster because it has 14 events, not because its ranking is better.
