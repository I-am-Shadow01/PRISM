# Source endpoint verification — 2026-12-05 ICT

Read-only re-verification of every endpoint in `sources.json` and `sources.candidates.json`, plus licensing research. No file in `data/`, no source enabled, no `sources*.json` edited. Time of probes: 2026-12-05 22:00–22:10 ICT. Observed = measured response. Inference is labelled.

## Method

- Python 3.11 `urllib.request` with `NoRedirect`, UA `PRISM-private-research/0.1`, `timeout=12`, read cap 1,000,000 bytes, 1.5 s between requests, sequential. Earthquake re-probed at 4,000,000 bytes (the app's own parser cap) to finish the parse.
- `curl.exe --max-time 15` used only to cross-check the parliament host (TCP vs TLS).
- DGA license PDF downloaded to the OS temp dir (2 MB cap) and read with PyMuPDF; not stored in the repo.
- Policy pages read with the web reader. Thai console output was decoded in Python, not inferred from mojibake.

## `sources.json` (active) — measured

| id | HTTP | bytes | items | usable (title+link) | newest pubDate (UTC / ICT) | latency |
|---|---|---|---|---|---|---|
| matichon | 200 | 666,699 | 50 | 50 | 2026-12-05T14:41Z / 21:41 | 672 ms |
| khaosod | 200 | 598,338 | 50 | 50 | 2026-12-05T14:32Z / 21:32 | 750 ms |
| prachatai | 200 | 600,585 | 10 | 10 | 2026-12-04T00:01Z / 07:01 Dec 4 | 719 ms |
| thailand | 200 | 4,538 | 5 | 5 | 2026-09-08T04:47Z / 11:47 Sep 8 | 578 ms |
| isra | 200 | 891 | **0** | **0** | none | 250 ms |
| tmd-cap | 200 | 8,548 | 4 | 4 | 2026-12-04T15:49Z / 22:49 Dec 4 | 219 ms |

Observed: `isra` now returns an empty `<channel>` (`lastBuildDate` Sat, 05 Dec 2026 22:03:39 +0700). The prior baseline ("5/6 usable") no longer holds for this feed. `thailand` is stale by ~3 months. `prachatai` last item is ~1 day old.

## `sources.candidates.json` — measured

| id | HTTP / result | bytes | items | usable | freshness |
|---|---|---|---|---|---|
| tmd-east-forecast | 200 XML | 2,361 | 1 | 1 | `pubDate` present: `Sat, 05 Dec 2026 16:30:52 +07:00` |
| tmd-warning-news | 200 XML | 103,521 | 35 | **0** | newest parseable date 2025-04-14T22:17Z (2025-04-15 05:17 ICT) |
| tmd-earthquake | 200 XML | 1,167,384 | 2,638 | **0** | 0 links, 0 dates (items hold title/author/description only) |
| soc-gazette-catalog | 200 JSON | 85,635 | 37 resources | n/a | metadata modified 2026-04-29T07:22Z |
| parliament-bills | **no response** | — | — | — | TLS handshake timeout ×2 (12 s); curl TCP connect timeout (15 s) |
| sec-open-data | 200 HTML | 45,275 | n/a | n/a | client-rendered shell; no JSON API verified |
| sec-old-portal | **DNS fail** | — | — | — | `getaddrinfo failed`, 141 ms |
| bot-interest-rates | 200 HTML | 22,753 | n/a | n/a | product page; API key required, no live query |
| ddc-vector-surveillance-catalog | 200 JSON | 57,421 | 13 resources | n/a | metadata modified 2026-09-25T05:09Z; 2026 CSV listed |
| moe-news | 200 RSS | 120,611 | parse fail | 0 | `XML declaration not at start of entity: line 3, column 0` |
| moe-student-statistics | 200 HTML | 214,724 | n/a | n/a | dataset page; no live API tested |

Notes (observed):
- `tmd-earthquake` is **not** "oversize"; it is fully readable at 1.17 MB but structurally unusable for the current parser: no `<link>`, no `<pubDate>`, no `<guid>` on any of 2,638 items.
- `tmd-east-forecast` has a date, but the app's `parse_date` returns `None` for `+07:00` colon offsets: `email.utils.parsedate_to_datetime` drops the offset (naive result), so the item would be stored with a missing date.
- `tmd-warning-news` has 35 items with dates but no usable links; content dates back to Apr 2025.
- Both CKAN catalogs report `license_title`/`license_id` = `อื่นๆ` ("Other"); SOC's `license_id_other` = `ไม่มี` ("none"), DDC's is empty. `isopen: false` on both.
- Parliament was reachable on 2026-12-04 (200, 5,125 B, total 332) but not from this network today (HTTP and HTTPS, two clients). Observed network failure, not proof the service is down.

## Licensing findings

1. **TMD website policy** — https://www.tmd.go.th/content/policy. Observed Thai text: §3.3 permits automation only through channels the department provides; §3.5 forbids copying/reproducing/selling without express permission; §4.2 requires written notice for homepage links and written consent for deep links; §6.1 reserves IP. RSS access is a provided channel, but it is not a redistribution licence. The `usage` string "Official open RSS" in `sources.json` must not be read as approval.
2. **TMD GDCatalog — explicit open licence** — https://tmd.gdcatalog.go.th/. Observed: 33 datasets, every one `license_title`/`license_id` = **Open Data Common**, including `c4-1-3-1` "ข้อมูลประกาศและเตือนภัย" (API `https://data.tmd.go.th/api/WeatherWarningNews/v2/`) and `c4-1-1-1` "ข้อมูลข่าวพยากรณ์อากาศประจำวัน" (API `https://data.tmd.go.th/api/DailyForecast/v2/`). GDC standard definition (https://gdhelppage.gdcatalog.go.th/p00_03_new7.html): G0 Open Data Common = use, reproduce, distribute, modify **with no restrictions**; commercial use allowed; attribution not required. Observed API responses: WeatherWarningNews 200, 463 B, `<Warnings/>` empty (last build 2026-12-05 22:09:15); DailyForecast 200, 20,389 B, one current document dated 5 Dec 2026 17:00; WeatherForecast7Days 200, 358,012 B; TMDForecastDaily JSON 200, 343,952 B (`success: true`).
3. **DGA Open Government License v1.0 (10 June 2021)** — https://data.go.th/en/pages/dga-open-government-license and the English PDF linked there. Observed text: users may copy, publish, distribute and process data, must attribute the source, no fee, no territory/period limit. This is a platform-level grant; the SOC and DDC dataset records still say "Other"/"none", so a dataset-specific grant is not explicit (inference: do not treat the platform terms alone as clearance for those records without confirmation).
4. **Parliament catalog `lis01`** — prior observation (2026-12-04) recorded a CC Attribution-NonCommercial label and public access; exact CC version was not shown and was not re-verified today because the host is unreachable. Noncommercial, attributed reuse is plausible, but it is not verified today.
5. **thailand.go.th** — https://www.thailand.go.th/terms (PRD website terms). Observed: §3.3 automated access only via provided channels, §3.5 no reproduction/resale without permission, §4.2 written consent for deep links, §6.1 IP reserved. Not a reuse licence.
6. **BOT API** — https://portal.api.bot.or.th/terms. Observed: no reuse licence grant and no attribution clause; use is at the user's responsibility; API key required. Not cleared.
7. **Media RSS** (matichon, khaosod, prachatai, isra) — no licence statement in the feeds; publisher copyright applies (inference from absence of a grant). Not cleared.

## Release-cleared verdict

"Release-cleared" = an explicit, verifiable licence that permits metadata reuse in a free noncommercial prototype.

| Source | Verdict |
|---|---|
| matichon, khaosod, prachatai, isra | **Not cleared** (no licence; copyright) |
| thailand | **Not cleared** (restrictive site terms) |
| tmd-cap (RSS) | **Not cleared** (website policy §3.5/§4.2) |
| tmd-east-forecast (RSS) | **Not cleared** (same policy) |
| tmd-warning-news (RSS) | **Not cleared** + 0 usable links |
| tmd-earthquake (RSS) | **Not cleared** + unusable (no links/dates) |
| soc-gazette-catalog | **Not cleared** (licence "Other"/none) |
| parliament-bills | **Conditional only** (CC BY-NC observed 2026-12-04; host unreachable, version unconfirmed) |
| sec-open-data | **Not cleared** (no verified API/licence) |
| bot-interest-rates | **Not cleared** (no reuse grant; key required) |
| ddc-vector-surveillance-catalog | **Not cleared** (licence "Other"/none) |
| moe-news, moe-student-statistics | **Not cleared** (restrictive/unstated terms) |
| **TMD open-data API (WeatherWarningNews, DailyForecast, etc.)** | **Release-cleared** — Open Data Common, no restrictions |

Genuinely release-cleared candidates: **1** — TMD's GDCatalog datasets served from `data.tmd.go.th`, *not* the TMD RSS endpoints. Zero of the endpoints currently listed in either JSON file are release-cleared. The parliament CC BY-NC record is a possible second after the host returns and the exact version/scope is read.

## Blockers and next actions

- **Active-source regression:** `isra` returns 0 items. Re-check later; do not count it as operational until it repopulates.
- **Parliament unreachable** from this network today (both 80/443, urllib and curl). Retry from another network before relying on the CC BY-NC label.
- **TMD path:** the RSS endpoints are under restrictive website policy; the same warning/forecast content is published on `data.tmd.go.th` under Open Data Common. Prefer a bounded adapter for `WeatherWarningNews`/`DailyForecast` and retire the TMD RSS candidates. Get the exact API quota/uid in writing if available; current responses use public demo keys.
- **Parser defects to fix before any TMD RSS use:** colon-offset `pubDate` (`+07:00`) yields a missing date; earthquake feed has no link/date fields at all.
- **Stale feeds:** `thailand` (Sep 8) and `tmd-warning-news` (Apr 2025) are not usable as freshness sources.
- **Licensing caveat:** G0/Open Data Common imposes no attribution, but PRISM should still display the publisher for user trust. DGA platform terms do not override the SOC/DDC "Other/none" record fields without confirmation.

## Addendum — 2026-12-06: Wikipedia timelines cleared for the demo

This addendum does not retroactively change the 2026-12-05 verdicts above. It
records a new reuse path used only by the separate demo registry.

- **Wikimedia Terms of Use** — https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use.
  Observed text: text submitted to Wikimedia projects is licensed under
  **Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)**
  (and GFDL; reusers may comply with either). The Terms also require attribution
  and note that reusers are responsible for lawful reuse.
- **Thai Wikipedia page** `ประเทศไทยใน พ.ศ. 2569` —
  `https://th.wikipedia.org/w/api.php?action=parse&page=...&prop=text|revid`.
  Observed 2026-12-06: HTTP 200, revision `13450102`, 13 usable December items,
  each with a cited external source. The page is live and community-edited;
  revisions change during the day. The adapter pins the revision in every row URL
  (`oldid=...`) and extracts up to three cited originals.
- **English Wikipedia page** `2026 in Thailand` — revision `1389422155`, one usable
  December item on 2026-12-06. The adapter only allows the `th.wikipedia.org` and
  `en.wikipedia.org` API hosts and the `action=parse` endpoint.
- **Reuse implemented:** summary text is shortened; the UI credits the publisher,
  links the licence, links the pinned revision, and says the text was summarised
  and shortened. Cited articles are linked, not copied.
- **Operational caveat:** a live wiki page can be edited or deleted after
  ingestion. The cached snapshot still serves with its real age; this is not a
  guarantee of future availability. The page must be re-checked before recording
  the final video.

Release-cleared demo verdict: **Thai/English Wikipedia timeline text (CC BY-SA
4.0) + TMD open data (Open Data Common G0)** are usable with attribution. Media
RSS, TMD CAP RSS and the earlier candidates remain **not cleared** for public
redistribution.
