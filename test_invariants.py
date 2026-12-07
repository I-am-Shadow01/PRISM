"""Invariants and randomized checks for budgets, grouping and source links.

These complement the regression tests: randomized checks are evidence over the
sampled inputs, not a proof for every possible input.
"""
import datetime as dt
import json
import random
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import prism
import serve


def iso(day):
    return f"2026-12-{day:02d}T12:00:00+07:00"


class BudgetInvariants(unittest.TestCase):
    def test_budget_never_exceeded_and_only_eligible_events(self):
        rng = random.Random(20261206)
        for _ in range(200):
            events = []
            for i in range(rng.randint(0, 18)):
                events.append({
                    "id": f"e{i}", "score": rng.uniform(0, 120),
                    "costSeconds": rng.randint(1, 400), "tier": rng.choice("ABC"),
                    "fresh": rng.choice([True, True, False]),
                })
            for minutes in (1, 3, 5, 10, 15):
                selected = prism.brief(events, minutes)
                ids = [e["id"] for e in selected]
                self.assertLessEqual(sum(e["costSeconds"] for e in selected), minutes * 60)
                self.assertEqual(len(ids), len(set(ids)))
                self.assertTrue(all(e["tier"] != "C" and e["fresh"] for e in selected))
                self.assertTrue(set(ids) <= {e["id"] for e in events})

    def test_knapsack_matches_exhaustive_on_random_small_sets(self):
        rng = random.Random(7)
        for _ in range(100):
            events = [{"id": f"e{i}", "score": rng.randint(1, 40),
                       "costSeconds": rng.randint(1, 70), "tier": "A", "fresh": True}
                      for i in range(rng.randint(0, 9))]
            budget = rng.choice([60, 120, 180, 240])
            best = 0
            for mask in range(1 << len(events)):
                chosen = [e for i, e in enumerate(events) if mask >> i & 1]
                if sum(e["costSeconds"] for e in chosen) <= budget:
                    best = max(best, sum(e["score"] for e in chosen))
            got = sum(e["score"] for e in prism.brief(events, budget // 60))
            self.assertAlmostEqual(got, best, places=6)


class GroupingInvariants(unittest.TestCase):
    def test_cluster_is_a_partition_and_keeps_ids_unique(self):
        rng = random.Random(99)
        phrases = ["น้ำท่วมกรุงเทพ", "งบประมาณการศึกษา", "เลือกตั้งท้องถิ่น", "ราคาน้ำมัน",
                   "อากาศร้อนจัด", "รถไฟฟ้าสายใหม่"]
        for _ in range(50):
            count = rng.randint(0, 40)
            articles = [{"id": f"a{i}", "title": rng.choice(phrases) + f" ฉบับที่ {i}",
                         "published": iso(rng.randint(1, 10)), "url": f"https://example.com/{i}"}
                        for i in range(count)]
            events = prism.cluster(articles)
            ids = [a["id"] for e in events for a in e["sources"]]
            self.assertEqual(sorted(ids), sorted(a["id"] for a in articles))
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(len({e["id"] for e in events}), len(events))
            self.assertTrue(all(e["sources"] for e in events))


class LinkInvariants(unittest.TestCase):
    def test_safe_url_rejects_active_or_ambiguous_schemes(self):
        for bad in ("javascript:alert(1)", "data:text/html,x", "ftp://example.com/x",
                    "file:///etc/passwd", "https://user:pass@example.com/x",
                    "https:///nohost", "//example.com/x", ""):
            self.assertFalse(prism.safe_url(bad), bad)
        for good in ("https://example.com/x", "http://example.com/x?q=1"):
            self.assertTrue(prism.safe_url(good), good)

    def test_canonical_drops_tracking_and_fragment(self):
        self.assertEqual(prism.canonical("HTTPS://Example.COM/a/?utm_source=x&fbclid=y&b=2#frag"),
                         "https://example.com/a?b=2")

    def test_demo_registry_is_release_cleared_and_licensed(self):
        sources = json.loads((prism.ROOT / "sources.demo.json").read_text(encoding="utf-8"))
        self.assertEqual(len({s["id"] for s in sources}), len(sources))
        self.assertLessEqual({
            "wiki-th-timeline", "wiki-en-thailand", "tmd-open-warning",
            "tmd-open-daily", "tmd-open-seismic", "tmd-open-forecast7-region",
            "usgs-earthquake", "emsc-earthquake"}, {s["id"] for s in sources})
        self.assertTrue(sources)
        for source in sources:
            self.assertTrue(prism.release_cleared(source), source["id"])
            self.assertTrue(source.get("license"), source["id"])
            self.assertTrue(source.get("licenseUrl", "").startswith("https://"), source["id"])
            self.assertIn(source.get("method"), {"WIKIPEDIA-TIMELINE", "TMD-OPEN-DATA",
                                                 "USGS-EARTHQUAKE", "EMSC-EARTHQUAKE", "GFZ-EARTHQUAKE", "BLOGNONE-RSS"})


class WikiParserInvariants(unittest.TestCase):
    HTML = (
        '<h2 id="ธันวาคม">ธันวาคม</h2><ul>'
        '<li>1 ธันวาคม – เหตุการณ์ทดสอบที่ยาวพอสมควร: รายละเอียด'
        '<sup id="cite&#95;ref-1" class="reference"><a href="#cite_note-1">[1]</a></sup></li>'
        '<li>รายละเอียดต่อเนื่องที่ไม่มีวันที่กำกับ</li></ul>'
        '<h2 id="มกราคม">มกราคม</h2>'
        '<li id="cite&#95;note-1"><a href="https://example.com/story">ต้นฉบับ</a>'
        '<a href="https://th.wikipedia.org/wiki/X">wiki</a></li>'
    )

    def test_section_stops_at_next_heading(self):
        section = prism.wiki_section(self.HTML, "ธันวาคม")
        self.assertIn("เหตุการณ์ทดสอบ", section)
        self.assertNotIn("มกราคม", section)

    def test_headline_uses_lead_clause(self):
        self.assertEqual(prism.wiki_headline("เหตุการณ์ทดสอบ: รายละเอียด"), "เหตุการณ์ทดสอบ")
        self.assertEqual(prism.wiki_headline("A short headline. More detail."), "A short headline")

    def test_references_keep_only_external_http_links(self):
        refs = prism.wiki_references(self.HTML)
        self.assertEqual(refs["1"][0]["url"], "https://example.com/story")
        self.assertEqual(len(refs["1"]), 1)


class SeismicInvariants(unittest.TestCase):
    def setUp(self):
        self.now = mock.patch.object(prism, "now", return_value="2026-12-06T05:00:00+00:00")
        self.now.start()
        self.addCleanup(self.now.stop)

    def test_tmd_seismic_filters_region_magnitude_and_age(self):
        payload = [
            {"DateTimeUTC": "2026-12-06 03:22:16.000", "DateTimeThai": "2026-12-06 10:22:16.000",
             "OriginThai": "ประเทศเมียนมา (Myanmar)", "Magnitude": "3.1", "Depth": "10",
             "Latitude": "20.5", "Longitude": "99.9"},
            {"DateTimeUTC": "2026-12-05 20:35:43.000", "OriginThai": "ประเทศลาว (Laos)",
             "Magnitude": "1.2", "Depth": "10", "Latitude": "22.0", "Longitude": "102.2"},
            {"DateTimeUTC": "2026-12-05 12:00:00.000", "OriginThai": "ประเทศไทย",
             "Magnitude": "4.0", "Depth": "5", "Latitude": "10.0", "Longitude": "100.0"},
            {"DateTimeUTC": "2026-11-20 12:00:00.000", "OriginThai": "ประเทศลาว (Laos)",
             "Magnitude": "3.0", "Depth": "10", "Latitude": "10.0", "Longitude": "100.0"},
            {"DateTimeUTC": "2026-12-04 10:00:00.000", "OriginThai": "ประเทศจีน (China)",
             "Magnitude": "2.5", "Depth": "10", "Latitude": "30.0", "Longitude": "100.0"},
            {"DateTimeUTC": "2026-12-04 10:00:00.000", "OriginThai": "ไม่ทราบ",
             "Magnitude": "2.5", "Depth": "1", "Latitude": "5.0", "Longitude": "96.0"},
            {"DateTimeUTC": "2026-12-04 10:00:00.000", "OriginThai": "ต่ำกว่าเกณฑ์",
             "Magnitude": "2.0", "Depth": "1", "Latitude": "10.0", "Longitude": "100.0"},
            {"OriginThai": "ไม่มีวันที่", "Magnitude": "3.0", "Latitude": "10", "Longitude": "100"},
        ]
        source = {"id": "tmd-open-seismic", "publisher": "กรมอุตุนิยมวิทยา", "type": "government",
                  "url": "https://data.tmd.go.th/api/DailySeismicEvent/v1/?uid=demo&ukey=demokey&format=json",
                  "dataset": "DailySeismicEvent", "minMagnitude": 2.5, "days": 7,
                  "minLatitude": 5, "maxLatitude": 21, "minLongitude": 96, "maxLongitude": 106,
                  "license": "Open Data Common (G0)", "licenseUrl": "https://data.go.th/pages/opendata-license"}
        with mock.patch.object(prism, "json_get", return_value=payload):
            rows, status = prism.fetch_tmd_open(source)
        self.assertTrue(status["ok"], status)
        self.assertEqual(len(rows), 3)
        self.assertEqual({r["title"] for r in rows}, {
            "แผ่นดินไหวขนาด 3.1 ประเทศเมียนมา (Myanmar)",
            "แผ่นดินไหวขนาด 4 ประเทศไทย",
            "แผ่นดินไหวขนาด 2.5 ไม่ทราบ",
        })
        self.assertTrue(all(r["url"].startswith(source["url"] + "#quake-") for r in rows))
        self.assertEqual(len({r["id"] for r in rows}), 3)
        self.assertTrue(all(r["license"] == "Open Data Common (G0)" for r in rows))
        self.assertIn("เวลาไทย 2026-12-06 10:22:16", rows[0]["summary"])
        self.assertEqual(status["freshWindowHours"], 72)

    def test_usgs_events_keep_citation_and_reject_unsafe_url(self):
        payload = {"features": [
            {"id": "us1", "properties": {"mag": 5.1, "place": "75 km NNW of Phôngsali, Laos",
                                         "time": 1795850000000,
                                         "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us1",
                                         "tsunami": 0},
             "geometry": {"coordinates": [101.0, 21.0, 10]}},
            {"id": "us2", "properties": {"mag": 4.2, "place": "unsafe",
                                         "time": 1795850000000, "url": "javascript:alert(1)"},
             "geometry": {"coordinates": [100.0, 10.0, 5]}},
        ]}
        source = {"id": "usgs-earthquake", "publisher": "USGS", "type": "government",
                  "url": "https://earthquake.usgs.gov/fdsnws/event/1/query",
                  "days": 7, "minMagnitude": 4.0, "minLatitude": 5, "maxLatitude": 21,
                  "minLongitude": 96, "maxLongitude": 106,
                  "license": "USGS public domain",
                  "licenseUrl": "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"}
        with mock.patch.object(prism, "usgs_json_get", return_value=payload):
            rows, status = prism.fetch_usgs(source)
        self.assertTrue(status["ok"], status)
        self.assertEqual(len(rows), 1)
        self.assertIn("แผ่นดินไหวขนาด 5.1", rows[0]["title"])
        self.assertEqual(rows[0]["citations"][0]["url"],
                         "https://earthquake.usgs.gov/earthquakes/eventpage/us1")
        self.assertEqual(rows[0]["license"], "USGS public domain")

    def test_usgs_empty_region_is_a_successful_empty_check(self):
        source = {"id": "usgs-earthquake", "publisher": "USGS", "type": "government",
                  "url": "https://earthquake.usgs.gov/fdsnws/event/1/query",
                  "license": "USGS public domain",
                  "licenseUrl": "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"}
        with mock.patch.object(prism, "usgs_json_get", return_value={"features": []}):
            rows, status = prism.fetch_usgs(source)
        self.assertTrue(status["ok"])
        self.assertTrue(status["empty"])
        self.assertEqual(rows, [])

    def test_tmd_regional_forecast_is_context_and_capped(self):
        payload = {"header": {"lastBuildDate": "2026-12-06 14:26:40"},
                   "OverallForecast": {"RegionForecast": [
                       {"RegionNameThai": "ภาคเหนือ", "DescriptionThai": "อากาศเย็น"},
                       {"RegionNameThai": "", "DescriptionThai": "missing name"},
                   ]}}
        source = {"id": "tmd-open-forecast7-region", "publisher": "กรมอุตุนิยมวิทยา",
                  "type": "government",
                  "url": "https://data.tmd.go.th/api/WeatherForecast7DaysByRegion/v2/?uid=demo&ukey=demokey&format=json",
                  "dataset": "WeatherForecast7DaysByRegion",
                  "license": "Open Data Common (G0)",
                  "licenseUrl": "https://data.go.th/pages/opendata-license"}
        with mock.patch.object(prism, "json_get", return_value=payload):
            rows, status = prism.fetch_tmd_open(source)
        self.assertTrue(status["ok"], status)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "พยากรณ์อากาศ 7 วัน ภาคเหนือ")
        self.assertEqual(rows[0]["summary"], "อากาศเย็น")
        self.assertEqual(rows[0]["tierCap"], "B")
        self.assertEqual(status["freshWindowHours"], 72)

    def test_tmd_forecast_identity_survives_dataset_rebuild(self):
        """TMD rewrites LastBuildDate per request; identity must follow the forecast text."""
        source = {"id": "tmd-open-forecast7-region", "publisher": "กรมอุตุนิยมวิทยา",
                  "type": "government",
                  "url": "https://data.tmd.go.th/api/WeatherForecast7DaysByRegion/v2/?uid=demo&ukey=demokey&format=json",
                  "dataset": "WeatherForecast7DaysByRegion",
                  "license": "Open Data Common (G0)",
                  "licenseUrl": "https://data.go.th/pages/opendata-license"}
        def payload(build):
            return {"header": {"lastBuildDate": build},
                    "OverallForecast": {"RegionForecast": [
                        {"RegionNameThai": "ภาคเหนือ", "DescriptionThai": "อากาศเย็นถึงหนาว"}]}}
        with mock.patch.object(prism, "json_get", return_value=payload("2026-12-06 07:00:00")):
            first, _ = prism.fetch_tmd_open(source)
        with mock.patch.object(prism, "json_get", return_value=payload("2026-12-06 14:30:00")):
            second, _ = prism.fetch_tmd_open(source)
        self.assertEqual(first[0]["id"], second[0]["id"])
        self.assertEqual(first[0]["url"], second[0]["url"])
        self.assertNotEqual(first[0]["published"], second[0]["published"])

        changed = payload("2026-12-06 14:30:00")
        changed["OverallForecast"]["RegionForecast"][0]["DescriptionThai"] = "อากาศร้อน"
        with mock.patch.object(prism, "json_get", return_value=changed):
            third, _ = prism.fetch_tmd_open(source)
        self.assertNotEqual(first[0]["id"], third[0]["id"])

    def test_emsc_events_keep_citation_and_empty_is_success(self):
        payload = {"features": [{
            "id": "20261130_0000033",
            "properties": {"unid": "20261130_0000033", "mag": 3.0,
                           "time": "2026-11-30T03:29:35.0Z", "flynn_region": "MYANMAR",
                           "depth": 3.0},
            "geometry": {"coordinates": [98.578, 20.603, -3.0]},
        }]}
        source = {"id": "emsc-earthquake", "publisher": "EMSC", "type": "research",
                  "url": "https://www.seismicportal.eu/fdsnws/event/1/query",
                  "days": 7, "minMagnitude": 2.5, "minLatitude": 5, "maxLatitude": 21,
                  "minLongitude": 96, "maxLongitude": 106,
                  "license": "CC BY 4.0",
                  "licenseUrl": "https://www.seismicportal.eu/terms.html"}
        with mock.patch.object(prism, "emsc_json_get", return_value=payload):
            rows, status = prism.fetch_emsc(source)
        self.assertTrue(status["ok"], status)
        self.assertEqual(len(rows), 1)
        self.assertIn("แผ่นดินไหวขนาด 3 MYANMAR", rows[0]["title"])
        self.assertIn("unid=20261130_0000033", rows[0]["citations"][0]["url"])
        self.assertEqual(rows[0]["license"], "CC BY 4.0")
        self.assertEqual(rows[0]["tierCap"], "B")

        with mock.patch.object(prism, "emsc_json_get", return_value={"features": []}):
            rows, status = prism.fetch_emsc(source)
        self.assertTrue(status["ok"])
        self.assertTrue(status["empty"])
        self.assertEqual(rows, [])


class TierCapInvariants(unittest.TestCase):
    def test_cap_only_downgrades_and_never_caps_active_alerts(self):
        self.assertEqual(prism.capped_tier("A", [{"tierCap": "B"}]), "B")
        self.assertEqual(prism.capped_tier("C", [{"tierCap": "B"}]), "C")
        self.assertEqual(prism.capped_tier("A", [{"tierCap": "A"}]), "A")
        self.assertEqual(prism.capped_tier("A", [{"tierCap": "B"}], is_active=True), "A")
        self.assertEqual(prism.capped_tier("A", [{}]), "A")


class RetryInvariants(unittest.TestCase):
    class Response:
        def __init__(self, body):
            self.body = body
            self.headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size=-1):
            return self.body[:size] if size >= 0 else self.body

    def test_transient_429_is_retried_but_404_is_not(self):
        error_429 = urllib.error.HTTPError("https://example.com/x", 429, "rate limited",
                                           {"Retry-After": "0"}, None)
        response = self.Response(b"{}")
        with mock.patch.object(prism, "_open_once", side_effect=[error_429, response]) as opener, \
             mock.patch.object(prism.time, "sleep") as sleep, \
             mock.patch.dict(prism.HOST_MIN_INTERVAL, {"example.com": 0}):
            raw, _ = prism.bounded_get("https://example.com/x", {}, attempts=2)
        self.assertEqual(raw, b"{}")
        self.assertEqual(opener.call_count, 2)
        sleep.assert_called_with(0.0)

        error_404 = urllib.error.HTTPError("https://example.com/x", 404, "missing", {}, None)
        with mock.patch.object(prism, "_open_once", side_effect=error_404) as opener, \
             mock.patch.dict(prism.HOST_MIN_INTERVAL, {"example.com": 0}):
            with self.assertRaises(urllib.error.HTTPError):
                prism.bounded_get("https://example.com/x", {}, attempts=3)
        self.assertEqual(opener.call_count, 1)


class OutageInvariants(unittest.TestCase):
    def test_refresh_rebuilds_events_after_ingest(self):
        with mock.patch.object(serve.subprocess, "run") as run:
            serve.refresh_once(demo=True)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual([Path(args[2]).name for args in commands], ["ingest", "build"])
        self.assertTrue(all("--demo" in args for args in commands))
        self.assertTrue(all(call.kwargs["check"] for call in run.call_args_list))

    def test_empty_source_with_old_check_is_unverified_not_recent(self):
        now = dt.datetime(2026, 12, 6, tzinfo=dt.timezone.utc)
        data = {
            "sourceStatus": [{"id": "s", "publisher": "p", "ok": True, "count": 0,
                              "checked": "2026-12-05T20:00:00+00:00",
                              "lastPublished": None}],
            "events": [],
        }
        served = serve.current_data(data, current=now)
        self.assertEqual(served["sourceStatus"][0]["freshness"], "unverified")

    def test_cached_events_survive_source_outage_with_age_visible(self):
        data = {
            "updated": "2026-12-01T00:00:00+00:00",
            "sourceStatus": [{"id": "s", "publisher": "p", "ok": False,
                              "checked": "2026-12-01T00:00:00+00:00",
                              "lastPublished": "2026-12-01T00:00:00+00:00"}],
            "events": [{"id": "e", "score": 1, "published": iso(1),
                        "sources": [{"id": "a", "published": iso(1), "sourceId": "s"}]}],
        }
        served = serve.current_data(data)
        self.assertEqual(len(served["events"]), 1)
        self.assertEqual(served["sourceStatus"][0]["freshness"], "unavailable")
        self.assertIsNotNone(served["sourceStatus"][0]["checkAgeMinutes"])

    def test_recent_check_but_old_content_is_stale(self):
        now = dt.datetime(2026, 12, 6, tzinfo=dt.timezone.utc)
        data = {
            "sourceStatus": [{"id": "s", "publisher": "p", "ok": True,
                              "checked": "2026-12-05T23:50:00+00:00",
                              "lastPublished": "2026-11-20T00:00:00+00:00"}],
            "events": [{"id": "e", "score": 1, "published": iso(1),
                        "sources": [{"id": "a", "published": iso(1), "sourceId": "s"}]}],
        }
        served = serve.current_data(data, current=now)
        self.assertEqual(served["sourceStatus"][0]["freshness"], "stale")


if __name__ == "__main__":
    unittest.main()
