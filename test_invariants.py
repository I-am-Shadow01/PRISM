"""Invariants and randomized checks for budgets, grouping and source links.

These complement the regression tests: randomized checks are evidence over the
sampled inputs, not a proof for every possible input.
"""
import datetime as dt
import json
import random
import unittest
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
        self.assertTrue(sources)
        for source in sources:
            self.assertTrue(source.get("releaseCleared"), source["id"])
            self.assertTrue(source.get("license"), source["id"])
            self.assertTrue(source.get("licenseUrl", "").startswith("https://"), source["id"])
            self.assertIn(source.get("method"), {"WIKIPEDIA-TIMELINE", "TMD-OPEN-DATA"})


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
