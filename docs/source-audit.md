# Primary-source audit — 2026-12-04 ICT

Scope: read-only discovery and bounded requests from the PRISM Windows workspace, 23:39–23:40 ICT. All new candidates are disabled in `sources.candidates.json`; **do not merge that file wholesale into sources.json**. No ingestion/build, service restart, shared-data refresh, keys, or paid service. Public accessibility, parser compatibility, factual reliability, freshness and legal reuse are separate checks.

## 2026-12-05 re-verification and licence update

A second read-only pass re-probed every active and candidate endpoint and checked
the licence records. Full measured detail: `docs/source-verification-2026-12-05.md`.

- **One release-cleared path found:** TMD's GDCatalog datasets served from
  `data.tmd.go.th` are labelled **Open Data Common (G0)**. G0 permits use,
  reproduction, distribution and modification without restrictions; commercial
  use is allowed and attribution is not required. The active registry now has a
  bounded `TMD-OPEN-DATA` adapter for `WeatherWarningNews` and `DailyForecast`.
  These are the only sources marked `releaseCleared: true` in the private
  registry (`sources.json`).
- **TMD RSS is still not cleared.** The website policy sections 3.3/3.5/4.2/6.1
  restrict reproduction and deep links. `tmd-cap` remains private-research only
  and is labelled as such in `sources.json`.

**2026-12-06 update:** a second release-cleared path was added for the demo
only — Thai/English Wikipedia timelines under CC BY-SA 4.0, with revision-pinned
attribution and cited original links. It is in `sources.demo.json`, not the
private media registry. The demo also now includes TMD `DailySeismicEvent` under
the same G0 licence and the USGS earthquake API (public domain), both with fixed
regional filters. See `docs/demo-release-cleared.md`.

**2026-12-06 coverage expansion:** the demo now has 8 release-cleared feeds from
4 publishers (Wikimedia, TMD, USGS, EMSC), up from 6. Added
`tmd-open-forecast7-region` (G0) and `emsc-earthquake` (CC BY 4.0). Fifteen
candidates were probed with `source_probe.py`: 4 passed the technical and licence
gate on that run, a 5th (EMSC) is accepted despite intermittent upstream 502s, and
3 of the 4 passing TMD datasets were rejected on editorial value for duplicating an
existing feed. The tenfold target (60 feeds) is not reachable lawfully: Thai media
has no reuse licence, government RSS is mostly stale or broken, and open-data
portals publish datasets rather than news. Full reasoning, per-candidate verdicts
and the four actions that would actually move the number:
`docs/source-coverage-2026-12-06.md`, `docs/evidence/source-probe.json`.

**2026-12-06 demo-source probe (none added):** VOA Thai RSS endpoints are
reachable, but every feed checked had its newest item in March 2025 or earlier,
so it cannot supply current news for the December 2026 demo (VOA reuse terms were
not relied on). Thai Wikinews returned zero recent main-namespace changes and its
main page exposed no current article links. Global Voices Thai returns 404 and
the Thai feed is empty; English Thailand coverage is sparse. None of these was
added to `sources.demo.json`.
- **BenarNews Thai and English were checked and rejected for freshness.** The
  reuse terms are explicit but conditional: non-commercial reuse with the credit
  “Copyright ©2015-2024, BenarNews. Used with the permission of BenarNews.”
  The Thai and English home pages observed on 2026-12-06 still led with
  March–April 2025 stories, so the feed cannot support a December 2026 demo.
- **NASA EONET and GDACS were checked and rejected for content.** EONET returned
  0 open events in a Thailand bounding box over 90 days; GDACS returned no
  Thailand events for 1 Nov–6 Dec 2026 (HTTP 204) and no clear reuse statement
  was found on the pages checked.
- **TMD `DailySeismicEvent` and the USGS earthquake API were added.** TMD is the
  same Open Data Common (G0) GDCatalog family as the existing TMD adapters.
  USGS states that most USGS information is in the U.S. public domain; the demo
  uses metadata and event links only, with no endorsement implied. Both adapters
  filter by a fixed Thailand-region box, magnitude and a 7-day window; those are
  PRISM choices, not official ratings.
- **Isra regressed to an empty channel** (HTTP 200, 891 bytes, zero items).
  It must not be counted as operational.
- **Parliament was unreachable today** (TLS/TCP timeouts from this network), so
  its previously observed CC BY-NC label could not be re-verified.
- **TMD warning RSS has 35 items but zero usable links; earthquake RSS has 2,638
  items but no links or dates.** The earthquake feed is structurally unusable,
  not oversized.
- The media feeds (Matichon, Khaosod, Prachatai, Isra) still have no reuse
  licence. A public demo remains blocked until their terms are resolved or the
  demo is restricted to release-cleared sources.

## Findings and measured probes

Seven endpoints plus the old SEC portal were probed once each (eight HTTP attempts total). GET only, explicit PRISM user-agent, 12 s timeout, no redirects, 1,000,000-byte read cap, at most four workers across distinct hosts, 2 s pause between TMD requests; no payloads written to disk. Dates and schema details below are observed, not simulated. Source URLs are provided for audit and are not approved public-facing links.

| Source | Observed response | Freshness / suitability | Release gate |
|---|---|---|---|
| TMD east daily forecast | 200 XML, 1,988 bytes, 1 item with title/link, 1,343 ms | Published 4 Dec 2026 21:59:41 ICT; RSS shape fits existing parser, not tested through full ingestion | TMD policy consent; forecast is not a warning |
| TMD warning-news | 200 XML, 103,521 bytes, 35 items, zero nonempty title+link pairs, 438 ms | First three dates April 2025, February 2025, December 2022; order/latest not verified | Reject for current parser; use CAP rather than infer missing links |
| TMD earthquake-report | 200 XML, read stopped at 1,000,001 bytes, 828 ms | No full parse or freshness result; existing parser cap is 4 MB, so not proven oversized for PRISM | Bound response and verify terms/fields before enabling |
| Parliament term 26 bills | 200 JSON, 5,125 bytes, success=true, 3 rows sampled of reported total 332, 188 ms | CKAN schema includes title, proposer, status, details, Buddhist year. Catalog content last update 19 Sep 2024, catalog modified 2 Dec 2025; actual row freshness not established | Noncommercial attribution + exact license/version review, separate JSON adapter and snapshot semantics |
| SOC Gazette catalog | 200 JSON, 85,635 bytes, success=true, 391 ms | Catalog metadata modified 29 Apr 2026; monthly archive through Apr 2026; catalog not a live law feed | API manual and data license unresolved; separate adapter |
| DDC vector-borne surveillance catalog | 200 JSON, 57,421 bytes, success=true, 297 ms | Catalog metadata modified 25 Sep 2026, annual CSVs through 2025, not real-time alerts | No verified reuse grant; aggregate context only; no case rows downloaded |
| MOE news | 200 RSS MIME, 120,611 bytes, 3,203 ms | XML parser rejects declaration at line 3 column 0; no usable count/freshness known | Review terms; narrowly handle leading whitespace only after verified format |
| SEC legacy developer portal | DNS getaddrinfo failed, 141 ms | Migrated to new portal; new documentation page accessible via web retrieval, dynamic content not verified | Confirm current API/auth/license; no live endpoint tested |
| BOT interest rates | Documentation verified; no live API request | Policy rate and deposit/lending rates; API key required | No signup/key used; review permitted use |
| MOE aggregate student counts | Documentation verified; no live endpoint request | Half-yearly dataset, latest content 10 Nov 2025 | License unspecified; not news |

## Primary documentation and terms

- **TMD:** [official RSS directory](https://tmd.go.th/service/rss) lists CAP, warning, earthquake, and regional forecasts. [Website policy](https://www.tmd.go.th/content/policy) sections 3.3 and 3.4 restrict automation to provided channels and prohibit disruption. Section 3.5 limits reproduction or resale without express consent; section 4.2 requires written notice for homepage links and written consent for deep links. Section 6 reserves IP. The explicit RSS channel supports the read-only probe, but does not establish a redistribution or deep-link license. Existing `tmd-cap` usage text in sources.json must not be interpreted as release approval. Obtain specific permission or find an applicable explicit license before public deployment. CAP warning expiry/update handling remains separate from ordinary forecasts.
- **Law:** [SOC published Gazette catalog](https://data.go.th/dataset/dataset_02_04) and [agency GD catalog](https://gdcatalog.go.th/dataset/gdpublish-dataset-02-04) describe monthly JSON metadata, legal document links, and a live web-service manual. [Official manual link](https://soc.gdcatalog.go.th/dataset/16b88980-176d-4de8-9a1b-96682fb6b91c/resource/a1f0717c-c5a4-4e88-94ab-54c063b03621/download/ratchakitcha.pdf) could not be retrieved by the web reader; no PDF contents or API route parameters asserted. Catalog labels license “อื่นๆ” with “ไม่มี”, access unrestricted; do not infer a blanket license for every attached document. Gazette publication and legal effective dates must remain distinct. The catalog probe is not a law query.
- **Parliament:** [bill consideration dataset](https://catalog.parliament.go.th/dataset/lis01) explicitly lists CC Attribution Non-Commercial and public access. It does not identify an exact CC version in the displayed metadata. Its term-26 JSON download is a CKAN datastore query; reduced limit to three for the direct test. Use a paginated, bounded adapter only after confirming data/terms and actual current status; a bill is not enacted law. Keep stable bill identifiers and compare changes without inventing event dates. Noncommercial prototype use is plausible subject to scope, attribution and organizer rules; no public release authorization.
- **SEC:** [current SEC Open Data](https://secopendata.sec.or.th/), [API documentation](https://secopendata.sec.or.th/sec-open-apis), [dataset directory](https://secopendata.sec.or.th/datasets), and [official investor alert page](https://market.sec.or.th/public/idisc/th/InvestorAlert). The old developer portal's indexed migration notice identifies the new platform; direct DNS failed. New portal renders a loading shell in the web reader, so endpoint credentials, quota and license are not verified. [Website policy](https://www.sec.or.th/TH/Pages/Footer/WebsitePolicy.aspx) permits educational/informational use, printing and downloading subject to preserving meaning and content-specific restrictions, and restricts agency name/logo uses. No implied grant for a public commercial aggregator or API. Do not present an Investor Alert as a criminal finding.
- **BOT:** [interest rates product](https://portal.api.bot.or.th/portal/catalogue-products/interest-rates-1) documents API key via Authorization and 200 calls/hour; [statistics product](https://portal.api.bot.or.th/portal/catalogue-products/statistics-1) separately documents 2,000 calls/hour. [Terms](https://portal.api.bot.or.th/terms) require secure credentials, noninterference, and acceptance of no guarantees for accuracy/completeness/delay. No paid subscription assumed, no account created; keep disabled under current no-key prototype. Use observation/effective dates and revisions rather than calling each observation breaking news.
- **Health:** [DDC vector-borne event surveillance dataset](https://data.go.th/th/dataset/gdpublish-ddce-01) describes clustered event reporting and annual CSVs. Other license, public access, annual update frequency; metadata timestamps differ from observation dates. The direct CKAN catalog test returned metadata only. [DDC announcements](https://ddc.moph.go.th/dncd/newsmass.php) are human-readable; no documented RSS verified. Never publish identifiable case data; aggregate verified counts and communicate reporting delay.
- **Education:** [MOE website policy](https://www.moe.go.th/website-policy/) is indexed but full page not retrievable by web reader; exact reuse restrictions unresolved. WordPress-style feed was discovered by convention and direct GET, but XML is malformed. [MOE aggregate student statistics](https://new-migrate.data.go.th/dataset/gdpublish-dataset-15-57) explicitly says license not specified, with semiannual updates; use as context only after terms review. No current deadline/announcement API verified.
- [DGA open-government-license landing page](https://data.go.th/en/pages/dga-open-government-license) exists. Dataset-level terms still govern; a public CKAN response is not proof of open licensing.

## Integration recommendation

Keep active sources.json untouched. The candidate file is an audit registry, not runtime input; its method values include non-RSS formats and disabled flags ignored by the current loader. Only enable operator-approved sources after exact terms, stable canonical URL/title mapping, meaningful publication/effective timestamps, and adapter tests pass. For routine polling, suggested intervals in candidates are local conservative engineering choices, not official quotas: 3 hours for forecasts and 24 hours for historical datasets; honor Retry-After, conditional requests and backoff, stop on persistent 401/403/429, and never use a login bypass. Retain metadata only and original attribution. Keep historical data explicitly marked as such. Prioritize release-permitted fresh sources over growing the registry count. The only verified dated RSS item in this probe was TMD east; no candidate is release-cleared. No actual human-user impact or fact verification was measured.
