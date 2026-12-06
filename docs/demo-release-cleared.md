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

Licence evidence: [Wikimedia Terms of Use](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use)
states that submitted text is licensed under CC BY-SA 4.0; the TMD datasets are
listed under Open Data Common in the TMD GDCatalog. The demo UI prints the
licence, links to it, links to the pinned revision, and states that the text was
summarised and shortened. It does **not** copy the cited articles' text; those
links are for provenance.

## Run

```powershell
python prism.py ingest --demo
python prism.py build --demo
python serve.py --demo
# http://127.0.0.1:8769/
```

`--demo` uses `sources.demo.json` and `data-demo/`; the private `data/` snapshot
and `sources.json` are untouched. `python demo_test.py` rebuilds the demo and runs
the API + browser checks.

## Measured state (2026-12-06, local)

- 15 retained records → 14 semantic events (A 11 / B 3 / C 0).
- 7 events inside their freshness window. Wikipedia day-precision rows carry
  `freshWindowHours = 168`; the UI says "within 7 days" rather than pretending to
  hour precision.
- 3-minute brief: 4 events, exactly 180 estimated seconds.
- Evidence panel: revision-pinned Wikipedia link, summary, cited original link,
  licence and change notice. First cited original (`naewna.com`) resolved HTTP 200
  from this machine during `demo_test.py`; grouped event has 2 reports from the
  same publisher. Committed run: `docs/evidence/demo-test-2026-12-06.json`.
- Source panel: 3 connected sources with items, 1 connected source with no current
  warnings, all four `releaseCleared` and licence-labelled.
- Static text assets round-trip byte-for-byte: `/` 1,534 B, `/app.js` 4,373 B,
  `/style.css` 2,199 B with gzip (23,593 → 8,106 B); an identity request remains
  uncompressed and byte-identical. `demo_test.py` asserts both.

## What this proves / does not prove

Proves: the product can run end-to-end on lawfully reusable content; every served
source is licence-labelled; a reader can reach a cited original; the 3-minute
budget is respected on this dataset.

Does not prove: general-news coverage, independent corroboration, factual truth,
or fitness for a public launch. Only one event has two reports, and both are from
the same publisher (Thai Wikipedia); the UI already warns that source count is not
independent evidence. The Thai and English reports of the Suphan Buri shooting did
not merge (similarity below the conservative 0.92 threshold), so cross-language
corroboration is not claimed.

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
