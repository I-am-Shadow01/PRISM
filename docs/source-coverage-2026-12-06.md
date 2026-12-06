# Source coverage — 2026-12-06

What was asked: increase source coverage tenfold, from 6 to 60 feeds.

What was delivered: **8 release-cleared sources from 4 publishers**, up from 6.
This document records why the remaining 52 do not exist as lawfully reusable,
fresh, machine-readable, Thailand-relevant feeds — and what would change that.

Every number below is reproducible: `python -X utf8 source_probe.py` re-checks
each candidate with one bounded request and writes
`docs/evidence/source-probe.json`.

## What "source" means here

Counting endpoints is the wrong unit. Two TMD datasets on the same host are one
publisher, and they corroborate nothing about each other. PRISM therefore reports
two figures and never conflates them:

| Figure | Count | Meaning |
| --- | --- | --- |
| Release-cleared feeds | 8 | Distinct machine-readable endpoints with verified reuse terms |
| Independent publishers | 4 | Wikimedia, TMD, USGS, EMSC |

A tenth feed from TMD would raise the first number and leave the second at 4. That
is why the demo does not chase endpoint count.

## The eight feeds

| Feed | Publisher | Licence | Content |
| --- | --- | --- | --- |
| `wiki-th-timeline` | Thai Wikipedia | CC BY-SA 4.0 | Dated timeline entries |
| `wiki-en-thailand` | English Wikipedia | CC BY-SA 4.0 | Dated timeline entries |
| `tmd-open-warning` | TMD | Open Data Common (G0) | Weather warnings |
| `tmd-open-daily` | TMD | Open Data Common (G0) | Daily forecast |
| `tmd-open-seismic` | TMD | Open Data Common (G0) | Regional earthquakes |
| `tmd-open-forecast7-region` | TMD | Open Data Common (G0) | 7-day forecast per region |
| `usgs-earthquake` | USGS | Public domain | Regional earthquakes |
| `emsc-earthquake` | EMSC-CSEM | CC BY 4.0 | Regional earthquakes |

Two were added today: `tmd-open-forecast7-region` (substantive Thai forecast prose
per region, refreshed through the day) and `emsc-earthquake` (an independent
publisher that can corroborate or contradict TMD seismic readings).

## The fifteen candidates that were probed

Verdicts from `docs/evidence/source-probe.json`. "Usable" is a technical and
licence gate — reachable, parseable, fresh, reuse terms verified — not an
editorial judgement. Four passed on the 2026-12-06 run. A fifth, `emsc-earthquake`,
is accepted despite returning 502 on that run because it succeeded on repeated
earlier probes and is the only independent corroborator of TMD seismic readings.

| Candidate | Verdict | Measured reason |
| --- | --- | --- |
| `tmd-forecast7-region` | usable | 7 regions, newest same day |
| `tmd-weather-today` | usable | 128 stations — rejected below on value |
| `tmd-weather-3h` | usable | 128 stations — rejected below on value |
| `tmd-rain-regions` | usable | 2 regions — rejected below on value |
| `data-go-th-rss` | no-dates | 41 RSS datasets, no publication timestamps |
| `nasa-eonet` | empty | Valid and reusable; 0 open events over Thailand in 30 days |
| `mdes-news-rss` | licence-unverified | 15 items, no parseable dates, no reuse terms |
| `opsmoac-news` | licence-unverified | RSS redirects; listed items date from 2017 |
| `tmd-cap` | licence-unverified | Policy §3.3/3.5/4.2 restrict reuse and deep links |
| `fisheries-rss` | http-error | HTTP 404 |
| `reliefweb-thailand` | http-error | HTTP 410 Gone on the documented endpoint |
| `emsc-earthquake` | http-error | HTTP 502 on this run — accepted anyway, see below |
| `gdacs-thailand` | licence-unverified | 1 item, no dates; the only Thailand record was a Dec 2025 flood and no reuse statement was found |
| `air4thai` | error | TLS chain fails verification from Python; reuse terms unstated |
| `dwr-uat-feed` | error | TLS handshake timeout; only an August 2026 test item |

## Three feeds that passed the probe and were still rejected

Technical usability is necessary but not sufficient. These are lawfully usable and
fresh, and still make the brief worse:

- **`tmd-weather-today`** — one national "15.8–29.0 °C" line. The value is the
  minimum over a cold northern station at dawn against the maximum somewhere at
  noon: a number that describes no place. It also churns on every request.
- **`tmd-weather-3h`** — same stations, same fields, a different observation
  window. It produced "23.1–36.3 °C" beside the daily figure's "15.8–29.0 °C" for
  the same country on the same day. Two contradictory-looking temperature cards is
  noise, not context.
- **`tmd-rain-regions`** — returned two regions, one of them a single station
  summing to 0.0 mm. A "0.0 mm" card is a non-finding.

Keeping them would have taken the count from 8 to 11 and made the product worse.
The registry rule is: a feed must produce an item a reader would want in a
three-minute brief, and no other kept feed may already produce that item.

## A defect this work found

`tmd-open-forecast7-region` initially keyed each item on the dataset's
`LastBuildDate`. TMD rewrites that timestamp on every request, so each ingest
re-emitted the same unchanged forecast as a brand-new article: 7 items became 14,
then 21. Identity now follows the forecast text, so an unchanged forecast dedupes
and a changed one still registers as new. Regression test:
`test_tmd_forecast_identity_survives_dataset_rebuild`.

`emsc-earthquake` intermittently returns HTTP 502 upstream (roughly 1 in 4 probes).
It is treated as supplementary: retries were raised to four attempts with a 1 s
per-host gate, and the demo asserts that the seven core sources connect while
allowing EMSC to degrade to an honest "unavailable" row.

## The Thai media feeds, measured

The claim "Thai media has no reuse licence" is only half the story. The feeds also
mostly do not work. `source_probe.py --candidates sources.media.probe.json` probed
fourteen Thai outlets on 2026-12-06
(`docs/evidence/media-probe.json`):

| Feed | Result |
| --- | --- |
| Matichon | 50 items, same day |
| Khaosod | 50 items, same day |
| Prachachat | 30 items, same day |
| Bangkok Post | 10 items, same day |
| Blognone | 10 items, same day |
| Prachatai | 10 items, 2 days old |
| Nation Thailand | XML contains a DTD; refused by the hardened parser |
| VOA Thai | reachable, 0 items |
| Thai PBS, PPTV, Isra, Manager | HTTP 404 on the documented feed paths |
| Thairath | TLS chain contains a self-signed certificate |
| TNA (MCOT) | connection timeout |

So **6 of 14 are alive and current**, and **none of the six carries a reuse
licence**. That is the whole picture: the feeds exist and can be read, but they
cannot be republished.

PRISM therefore splits the two uses explicitly:

- **Private research** (`sources.json`) ingests them for ranking and grouping work.
  `bangkokpost` and `prachachat` were added today and verified live; the current
  private snapshot is 453 records → 395 events. Nothing produced from these feeds
  is published.
- **Public demo** (`sources.demo.json`) serves only the eight release-cleared feeds.
  A media feed must never appear there.

Removing an unlicensed feed from the public demo is not a technicality. The
competition rewards a product judges can open themselves, and a demo that
republishes Matichon's headlines is the fastest way to lose that argument.

## Why 60 is not reachable

Thailand's lawfully reusable, fresh, machine-readable news feeds number in the
single digits. The gap is not discovery effort — it is permission:

- **Thai media has no reuse licence.** Matichon, Khaosod, Prachatai, Isra, Bangkok
  Post, The Nation, Thai PBS and TNA either state all rights reserved or say
  nothing. RSS access is not a redistribution licence. Six of fourteen media feeds
  are still alive and current (measured above), so the blocker is permission, not
  availability — and ingestion without a licence is exactly what this project must
  not do publicly.
- **Government RSS is mostly broken or stale.** Of the agencies probed, only TMD's
  GDCatalog family is both current and explicitly open. Others 404, redirect,
  return test data, or publish 2017 job notices.- **Open-data portals publish datasets, not news.** `data.go.th`'s 41 RSS-format
  entries are local budget and procurement tables without publication dates.
- **International open feeds rarely cover Thailand.** EONET and GDACS are lawful
  and genuinely empty over this region in the current window.

## What would actually move the number

In rough order of value per unit of effort:

1. **Written permission from one Thai newsroom** (Bangkok Post, The Nation, Thai
   PBS or TNA) for headline-plus-link use. One agreement is worth more than any
   number of scraped feeds, because it adds a publisher that can corroborate
   others.
2. **TMD CAP release.** The CAP feed carries structured alerts rather than prose,
   which would upgrade warnings from `B` context to genuine `A` evidence.
3. **DDPM (ปภ.) disaster reporting** — a machine-readable feed would add an
   independent authority for floods and storms, which is the most common Thai
   emergency. Not verified in this pass; the agency currently publishes HTML.
4. **Air4Thai**, if the TLS chain is fixed publisher-side or the operator documents
   reuse terms. PM2.5 is the single most actionable Thai public-data signal and
   would materially improve the brief.

Until one of those lands, the honest figure is 8 feeds from 4 publishers, and the
demo says so on screen.
