# Thai source lab — 7 December 2026

This branch changes the backend and evidence data only. It is not a redesign,
publication, competition submission, or certification of any news claim.

## Two registers

- `sources.thai-catalog.json` is the searchable research register. It contains
  endpoints, direct official links, archives, key-gated APIs, explicit holds,
  and privacy exclusions. An entry is not automatically polled or published.
- `sources.demo.json` is the production-shaped demo allowlist. A source must
  have working transport, a known record shape, suitable cadence, known reuse
  conditions, and an explicit adapter. A record's evidence role is independent
  of its licence or its publisher's size.

`python -X utf8 source_catalog.py --domain media` lists media records.
`python -X utf8 source_catalog.py --probe --output audit.json` is a bounded
one-off audit: at most one HTTPS GET per host per invocation, no redirects,
no retries, one second between hosts, 1 MB per response. It stores counts,
dates and health metadata, not article content. Do not run it on a tight loop.
`docs/evidence/thai-source-catalog-2026-12-07.json` is a dated transport
snapshot, not a licence or recommendation. An HTTP 200 HTML page, metadata
object, empty channel, or stale date does not make a usable news feed. The final
inventory includes link-only and restricted sources deliberately not fetched.

## Candidate decisions

| Source | Product role / decision |
| --- | --- |
| [Blognone](https://www.blognone.com/contact) | Local demo candidate: original headlines only, author username, article link, CC BY 3.0. No body, photos, or wire copy. Tech discovery, never a truth vote. Feed named `atom.xml` actually returns RSS; some clients got 403. Never bypass the block. |
| [Thai Rath](https://www.thairath.co.th/terms-condition) | Valid and fresh RSS; narrow reuse terms for the site's own RSS display. Hold until the intended PRISM display and transformations are separately cleared. |
| [Thai PBS](https://www.thaipbs.or.th/org/terms-and-conditions/) / [Verify](https://www.thaipbs.or.th/verify/about) | Tested news RSS path 404; no blanket reuse. Link to a matching original report or to a fact-check about the precise claim. |
| Prachatai, Matichon, Khaosod, Bangkok Post, Prachachat | RSS transport works; keep discovery-only pending public-use rights. [Matichon, Khaosod and Prachachat share a group](https://www.matichon.co.th/heading-news/news_5542273), which is recorded for discovery but does not decide whether a specific claim has independent evidence. |
| [PRD](https://openapi-thainews.prd.go.th/) / [Thailand.go.th](https://thailand.go.th/public/index.php/terms) | Official API/RSS discovery only until transport and reuse gates both pass. A repost of a ministry's announcement isn't a second observation. |
| [TMD](https://data.tmd.go.th/api/index1.php) | Keep approved existing datasets. Warning verifies what TMD issued, forecast is not evidence an impact occurred, measurements remain scoped to the named event and scale. |
| [TPSO](https://index.tpso.go.th/document/cpig/post-month), [BOT](https://portal.api.bot.or.th/portal/catalogue-products/exchange-rates-1) | TPSO documented monthly read API, but schema/transport varies and licence for the live endpoint unverified. Link the exact release. BOT requires approved credentials. |
| [Parliament agenda](https://pis.parliament.go.th/PARWeb/doc/meeting-agenda/MeetingAgendaDetailForQRCode?meetId=354465&meetingId=n9FrIkpf-Cc6iBTobTE&openExternalBrowser=1) / [ECT](https://www.ect.go.th/ect_th/th/db_119_ect_th_cms_1/9125) | Official direct links for a session or the named district. Agenda is not a result, preliminary numbers are not certified results. |
| [DDC public reports](https://ddsdoe.ddc.moph.go.th/dds-portal/) | Link to public aggregate reports; restricted/person-level surveillance stays outside ingestion. |

## Say this to a reader

“This event has a source for discovery, but not necessarily a source for
verification. When we can identify what a source actually documents, we show
that scope; multiple links to one upstream record do not increase confidence.”

## Repeat locally

```powershell
python -X utf8 -m unittest
python -X utf8 prism.py ingest --demo
python -X utf8 prism.py build --demo
python -X utf8 export_static.py --out site
python -X utf8 benchmark_source_related.py
```

Read the demo through its 3/5/10/15-minute API and inspect each event's
`evidence.status`, `evidence.scope`, and `evidence.independentConfirmation`.
The old panel can render the scoped Thai uncertainty statement without any
frontend edit. The related-event speed comparison measures that stage only,
not network throughput, total build time, or the first page paint. Blognone
requests should be spaced at least ten minutes apart; the deployment job is
every thirty minutes. If the Blognone feed fails, keep its recent approved
cache if present; never substitute an unapproved outlet.

Local replay at 11:25 ICT: all 9 configured demo endpoints responded; Blognone
contributed 9 fresh credited headlines. The published-shaped local snapshot
contained 27 events; 26 were fresh, and the four reading budgets included
4, 7, 13, and 19 cards respectively. The evidence statuses were 22 unconfirmed,
2 context-only, 2 observations, and 1 multiple-report event. None is marked
independently confirmed merely for appearing on two providers.
