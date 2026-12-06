# Release-cleared demo — 2026-12-06

## Why this exists

The private research snapshot uses media RSS whose reuse terms are unresolved. It
must not be served publicly. This demo is a separate data directory and source
registry that contains only sources with a recorded reuse licence.

| Source | Licence | What is reused | Provenance shown |
|---|---|---|---|
| Thai Wikipedia timeline, `ประเทศไทยใน พ.ศ. 2569` | CC BY-SA 4.0 | Community-written event summaries, shortened | Revision permalink and up to three cited original articles per item |
| English Wikipedia, `2026 in Thailand` | CC BY-SA 4.0 | Community-written event summaries, shortened | Revision permalink and cited original article |
| TMD open data, `WeatherWarningNews` | Open Data Common (G0) | Official warning metadata | Official API endpoint and alert window |
| TMD open data, `DailyForecast` | Open Data Common (G0) | Official daily forecast metadata | Official API endpoint |
| TMD open data, `DailySeismicEvent` | Open Data Common (G0) | Regional earthquake metadata, filtered to M≥2.5 in a fixed Thailand-region box for the last 7 days | Official API endpoint; PRISM filter is disclosed |
| USGS earthquake API | USGS public domain | Regional earthquake metadata (M≥4.0) and event-page links | USGS event page; PRISM filter is disclosed |

Licence evidence: [Wikimedia Terms of Use](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use)
states that submitted text is licensed under CC BY-SA 4.0; the TMD datasets are
listed under Open Data Common in the TMD GDCatalog; the USGS copyright page
states that most USGS information is in the U.S. public domain and that
non-USGS material is excluded. The demo UI prints the licence, links to it, links
to the pinned Wikipedia revision, and states that Wikipedia text was summarised
and shortened. It does **not** copy the cited articles' text; those links are for
provenance. The earthquake adapters reuse metadata only, not article text, and
their magnitude/region filters are PRISM choices, not official ratings.

## Run

```powershell
python prism.py ingest --demo
python prism.py build --demo
python serve.py --demo --refresh-minutes 15
# http://127.0.0.1:8769/
```

`--demo` uses `sources.demo.json` and `data-demo/`; the private `data/` snapshot
and `sources.json` are untouched. `python demo_test.py` rebuilds the demo and runs
the API + browser checks.

## Measured state (2026-12-06, local)

- 26 retained records → 17 semantic events (A 11 / B 6 / C 0). The three
  retained TMD seismic records are capped at tier B: minor regional quakes are
  context and must not displace a verified Thai public-interest story in the
  3-minute brief. An official active CAP alert is never capped.
- 15 events inside their freshness window. Wikipedia day-precision rows carry
  `freshWindowHours = 168`; the UI says "within 7 days" rather than pretending to
  hour precision.
- 3-minute brief: 4 events, exactly 180 estimated seconds.
- Evidence panel: revision-pinned Wikipedia link, summary, cited original link,
  licence and change notice. First cited original (`naewna.com`) resolved HTTP 200
  from this machine during `demo_test.py`; two grouped events (the protest and a
  seismic cluster) each have 2 reports, but both reports in each group come from
  the same publisher. Committed run:
  `docs/evidence/demo-test-2026-12-06.json`.
- Source panel: 8 release-cleared feeds from 4 publishers (Wikimedia, TMD, USGS,
  EMSC), all licence-labelled. 6 have current items (Thai Wikipedia 13, English
  Wikipedia 1, TMD daily forecast 1, TMD seismic 3, TMD regional forecast 7, EMSC
  1); TMD warnings and USGS are connected but empty on this run. Empty is
  displayed as connected-with-no-new-items, not as a failure.
- Static text assets round-trip byte-for-byte: `/` 1,534 B, `/app.js` 4,430 B,
  `/style.css` 2,199 B with gzip (23,790 → 8,163 B); an identity request remains
  uncompressed and byte-identical. `demo_test.py` asserts both.
- Repeated live source check: 8 feeds × 3 runs = **23/24 successful checks**
  (`docs/evidence/source-health-2026-12-06.json`). The single miss is
  `emsc-earthquake`, which returns HTTP 502 upstream about one run in four; it is
  supplementary and degrades to an honest "unavailable" row. This is
  connectivity/parser success, not content quality or a guarantee for another
  network. Coverage rationale: `docs/source-coverage-2026-12-06.md`.

## Reliability changes

- Transient HTTP 408/425/429/5xx and network failures are retried up to three
  attempts with bounded backoff; `Retry-After` is honoured up to 5 s. Permanent
  4xx and malformed payloads fail fast.
- Per-host request starts are paced (1 s for Wikipedia, 0.4 s for TMD, 0.5 s for
  USGS) so the parallel adapters do not trip rate limits.
- Each source status carries an accumulated `successRate`; the UI shows it next
  to the last check time. `/api/health` reports `sourcesOk` and
  `sourceSuccessRate`.
- A failed source keeps the last readable snapshot and is marked unavailable; it
  does not silently count as fresh.

## What this proves / does not prove

Proves: the product can run end-to-end on lawfully reusable content; every served
source is licence-labelled; a reader can reach a cited original; the 3-minute
budget is respected on this dataset.

Does not prove: general-news coverage, independent corroboration, factual truth,
or fitness for a public launch. The two grouped events each have two reports, and
both reports in each group are from the same publisher (Thai Wikipedia for the
protest; TMD for the seismic cluster); the UI already warns that source count is
not independent evidence. The Thai and English reports of the Suphan Buri
shooting did not merge (similarity below the conservative 0.92 threshold), so
cross-language corroboration is not claimed.

## Fragility

The Wikipedia timeline is a live, community-edited page. Ingestion pins the
revision in each row URL, but the page can be edited or deleted after ingestion.
In that case the cached snapshot still serves until the seven-day working window
expires, and the source panel shows the actual check/content age. A feed outage
must not be presented as fresh verification; `demo_test.py` records cached-event
availability with all sources marked unavailable and verifies the mobile UI shows
"ไม่พร้อมใช้งาน" plus the real check age while cards remain readable.

## Still blocked

- Public deployment / judge-openable link: explicit authorization not given.
- General-news media reuse: no licence grant recorded.
- Real non-team testers: 0; the demo is software evidence only.
