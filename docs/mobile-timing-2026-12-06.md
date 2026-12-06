# Mobile timing and the measured bottleneck — 2026-12-06

## Method

`mobile_timing.py` starts the local server against one snapshot, opens Chrome
(Playwright) at 390×844, and uses CDP `Network.emulateNetworkConditions` at
**400 kbps down / 400 ms RTT**. It measures time from navigation commit to the
first event card being visible. `Accept-Encoding: identity` reproduces the
pre-fix response; `gzip` is the current response. Three runs per condition on the
same data and machine. This is emulation, not a physical phone or a real cellular
network.

## Result — full private snapshot (303 events)

| Condition | Wire bytes for `/api/feed?minutes=3` | Runs (ms) | Median |
|---|---:|---|---:|
| Before: identity | 589,386 | 13,695; 13,650; 13,645 | **13,650 ms** |
| After: gzip | 73,680 | 3,405; 3,391; 3,409 | **3,405 ms** |

- Payload: **8.0× smaller**.
- First-card time: **4.01× faster** on the emulated profile.
- Raw artifact: `data/evidence/mobile-timing.json` (ignored by Git; reproduce
  with `python mobile_timing.py --runs 3`). A committed copy:
  `docs/evidence/mobile-timing-full-2026-12-06.json`.

## Result — release-cleared demo (14 events)

| Condition | Runs (ms) | Median |
|---|---:|---:|
| Before: identity | 3,406; 3,362; 3,442 | **3,406 ms** |
| After: gzip | 2,386; 2,378; 2,368 | **2,378 ms** |

1.43× faster. The demo payload is already small, so the remaining time is mostly
the 400 ms RTT floor, HTML/CSS/JS and browser work. Unthrottled demo timings from
the latest `demo_test.py` run: first card 268 ms, switch to 3 minutes 269 ms,
open provenance 229 ms; across repeated runs these stay in the 185–398 ms range.
Committed copy: `docs/evidence/mobile-timing-demo-2026-12-06.json`.

## What changed

`serve.py` gzip-compresses API JSON when the client advertises gzip, adds
`Content-Encoding: gzip` and `Vary: Accept-Encoding`, and leaves uncompressed
responses unchanged. It is behaviour-preserving for clients and does not alter
routing, data, ranking or links.

## Why not 100×

The objective set 100× as a challenge target **only where a bottleneck could
plausibly reach it**. Here the pre-fix cost is 589 KB of JSON: 8× is the
compression ceiling, and the remaining 3.4 s is dominated by round trips and
browser work, not bytes. Reaching 100× would require removing the request and
render floor, which is not a payload fix. The honest result is 4.01× user-visible
time and 8× bytes on the same snapshot. No 100× claim is made.

## Caveats

- Three runs per condition; this is a smoke measurement, not a benchmark suite.
- Chrome CDP emulation is deterministic-ish but not a real handset, radio or
  carrier.
- The full snapshot includes media records that are not release-cleared; the
  timing result is a software measurement, not a claim that those records may be
  published.
- The demo is faster because it has 14 events, not because its ranking is better.
