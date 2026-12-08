"""Claim provenance and release isolation, with no network."""
from pathlib import Path
import copy
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import engine
import export_static
import prism
from source_evidence import attach, public_snapshot_valid, release_cleared

STAMP = "2026-12-07T10:00:00+07:00"


def row(aid, sid, route, **fields):
    return {"id": aid, "sourceId": sid, "url": route, "published": STAMP,
            "title": "Headline", "publisher": sid, **fields}


def event(*rows):
    return {"title": rows[0]["title"], "sources": list(rows)}


def quake(aid, sid, url, **kwargs):
    fields = {"magnitude": 3.3, "latitude": 15.2, "longitude": 99.4, "magnitudeType": "ml"}
    return row(aid, sid, url, **(fields | kwargs))


def obs_set():
    return (
        quake("t", "tmd-open-seismic", "https://data.tmd.go.th/api/DailySeismicEvent/v1/#quake-t"),
        quake("u", "usgs-earthquake", "https://earthquake.usgs.gov/earthquakes/eventpage/us123",
              originAgency="us", magnitude=3.4),
        quake("e", "emsc-earthquake", "https://www.seismicportal.eu/eventdetails.html?unid=xyz",
              originAgency="US", magnitude=3.4),
    )


def warning(**kwargs):
    fields = {"provider": "data.tmd.go.th", "sender": "TMD", "headline": "Headline", "sent": STAMP,
              "messageType": "Alert", "status": "Actual", "identifier": "issue-45"}
    return row("notice", "tmd-open-warning", "https://www.tmd.go.th/warning-and-events/warning-storm/45",
               alert=fields | kwargs)


class EvidenceTests(unittest.TestCase):
    def test_wiki_and_three_citations_are_not_evidence(self):
        lead = row("wiki", "wiki-th-timeline", "https://th.wikipedia.org/wiki/Thailand",
                   citations=[{"url": "https://www.tmd.go.th/warning/45"}] * 3)
        got = attach([event(lead, warning())])[0]["evidence"]
        self.assertEqual(got["status"], "unconfirmed")
        self.assertEqual(got["records"], [])
        self.assertEqual(got["citationLeadCount"], 1)
        self.assertFalse(got["independentConfirmation"])

    def test_existing_ui_note_preserves_context_and_is_idempotent(self):
        item = event(warning())
        item["uncertainty"] = "Existing scope warning."
        attach([item])
        expected = "Existing scope warning. " + item["evidence"]["noteTh"]
        self.assertEqual(item["uncertainty"], expected)
        attach([item])
        self.assertEqual(item["uncertainty"], expected)

    def test_warning_support_is_exactly_for_issuance(self):
        got = attach([event(warning())])[0]["evidence"]
        self.assertEqual((got["status"], got["scope"]), ("primary-record", "warning-issued"))
        self.assertTrue(got["records"][0]["recordUrlExact"])
        self.assertFalse(got["independentConfirmation"])

    def test_unmatched_headline_or_wrong_authority_is_not_confirmed(self):
        fake = warning()
        fake["url"] = "https://example.org/warning/45"
        for bad in (warning(headline="Other"), warning(sender="Other"),
                    warning(status="Test"), warning(sent=""), fake):
            self.assertEqual(attach([event(bad)])[0]["evidence"]["status"], "unconfirmed")

    def test_warning_feed_without_exact_document_does_not_claim_exact_link(self):
        record = warning()
        record["url"] = "https://data.tmd.go.th/api/WeatherWarningNews/v2/"
        got = attach([event(record)])[0]["evidence"]
        self.assertEqual(got["status"], "primary-record")
        self.assertFalse(got["records"][0]["recordUrlExact"])

    def test_forecast_is_context_not_outcome(self):
        forecast = row("forecast", "tmd-open-daily", "https://data.tmd.go.th/api/DailyForecast/v2/")
        got = attach([event(forecast)])[0]["evidence"]
        self.assertEqual(got["status"], "context-only")
        self.assertEqual(got["records"], [])

    def test_earthquake_origin_dedup_not_claiming_independence(self):
        tmd, usgs, emsc = obs_set()
        items = attach([event(tmd), event(usgs), event(emsc)])
        got = items[0]["evidence"]
        self.assertEqual(got["status"], "multiple-reports")
        self.assertEqual(len(got["records"]), 3)
        self.assertEqual(got["reportedOriginGroups"], 2)
        self.assertFalse(got["independentConfirmation"])

    def test_same_upstream_reports_count_once_even_across_two_domains(self):
        _, usgs, emsc = obs_set()
        got = attach([event(usgs), event(emsc)])[0]["evidence"]
        self.assertEqual(got["status"], "multiple-reports")
        self.assertEqual(len(got["records"]), 2)
        self.assertEqual(got["reportedOriginGroups"], 1)
        self.assertFalse(got["independentConfirmation"])

    def test_conflict_requires_comparable_magnitude_types(self):
        tmd, usgs, emsc = obs_set()
        emsc["magnitude"] = 5.4
        emsc["magnitudeType"] = "mw"
        got = attach([event(tmd), event(usgs), event(emsc)])[0]["evidence"]
        self.assertEqual(got["status"], "multiple-reports")
        emsc["magnitudeType"] = "ml"
        got = attach([event(tmd), event(usgs), event(emsc)])[0]["evidence"]
        self.assertEqual(got["status"], "estimates-differ")

    def test_comparison_exposes_real_values_without_merging_scales(self):
        tmd, usgs, emsc = obs_set()
        tmd.update(depthKm=0, origin="Myanmar")
        usgs.update(depthKm=10)
        emsc.update(depthKm=float("nan"), magnitudeType="mb", magnitude=5)
        got = attach([event(tmd, usgs, emsc)])[0]["evidence"]
        self.assertEqual(got["comparison"], {
            "depthRangeKm": [0, 10], "magnitudeByScale": [
                {"scale": "ml", "minimum": 3.3, "maximum": 3.4, "count": 2},
            ], "scalesNotComparable": True, "sharedUpstream": ["us"],
        })
        actual = {r["articleId"]: r for r in got["records"]}
        self.assertEqual(actual["t"]["observedAt"], STAMP)
        self.assertEqual(actual["t"]["region"], "Myanmar")
        self.assertIsNone(actual["e"]["depthKm"])
        self.assertFalse(actual["t"]["recordUrlExact"])
        self.assertTrue(actual["u"]["recordUrlExact"])
        self.assertFalse(got["independentConfirmation"])

    def test_warning_timeline_does_not_promote_fallback_timestamp(self):
        got = attach([event(warning(announcedAt=None, effective=STAMP,
                                    expires="2026-12-08T10:00:00+07:00"))])[0]["evidence"]
        record = got["records"][0]
        self.assertIsNone(record["announcedAt"])
        self.assertEqual(record["effectiveAt"], STAMP)
        self.assertEqual(record["expiresAt"], "2026-12-08T10:00:00+07:00")

    def test_near_date_is_not_sufficient(self):
        a, b, c = obs_set()
        b["latitude"] = 18.2
        c["published"] = "2026-12-07T10:02:00+07:00"
        got = attach([event(a), event(b), event(c)])[0]["evidence"]
        self.assertEqual(got["status"], "observation")
        self.assertEqual(len(got["records"]), 1)

    def test_ambiguous_swarm_does_not_inflate_support(self):
        tmd, usgs, emsc = obs_set()
        duplicated = emsc | {"id": "another-nearby", "magnitude": 4.0}
        got = attach([event(tmd), event(usgs), event(emsc), event(duplicated)])[0]["evidence"]
        self.assertEqual(got["status"], "observation")
        self.assertTrue(got["ambiguousMatch"])

    def test_no_transitive_spatial_linkage(self):
        tmd, usgs, emsc = obs_set()
        usgs["latitude"], emsc["latitude"] = 15.5, 14.9
        got = attach([event(tmd), event(usgs), event(emsc)])[0]["evidence"]
        self.assertEqual(got["status"], "observation")
        self.assertTrue(got["ambiguousMatch"])

    def test_lexical_entry_point_marks_discovery(self):
        wiki = row("discovery", "wiki-en-thailand", "https://en.wikipedia.org/wiki/Thailand")
        got = prism.cluster([wiki])[0]["evidence"]
        self.assertEqual(got["status"], "unconfirmed")


class PublishingTests(unittest.TestCase):
    def test_release_requires_explicit_license_and_not_research_only(self):
        allowed = {"releaseCleared": True, "license": "CC BY 4.0", "licenseUrl": "https://example.org/license"}
        self.assertTrue(release_cleared(allowed))
        for diff in ({"releaseCleared": "true"}, {"researchOnly": True}, {"disabled": True},
                     {"license": ""}, {"licenseUrl": "http://example.org/license"}):
            self.assertFalse(release_cleared(allowed | diff))

    def test_private_caches_do_not_bypass_public_gate(self):
        allowed = {"tmd-open-warning"}
        data = {"events": attach([event(warning())]), "sourceStatus": [{"id": "tmd-open-warning"}]}
        self.assertTrue(public_snapshot_valid(data, allowed))
        private = row("private", "other", "https://example.org/private")
        for field in ("sourceStatus", "sources", "records"):
            bad = copy.deepcopy(data)
            if field == "sourceStatus":
                bad[field].append({"id": "other"})
            elif field == "sources":
                bad["events"][0]["sources"].append(private)
            else:
                bad["events"][0]["evidence"]["records"].append({"sourceId": "other"})
            self.assertFalse(public_snapshot_valid(bad, allowed))
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "events.json").write_text(json.dumps(bad), encoding="utf-8")
            with patch.object(export_static, "reset_dir") as reset:
                with self.assertRaisesRegex(ValueError, "not cleared"):
                    export_static.export(root, root, root / "output")
                reset.assert_not_called()

    def test_disabled_cached_source_is_not_approved(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "sources.demo.json").write_text(json.dumps([{
                "id": "tmd-open-warning", "releaseCleared": True, "disabled": True,
                "license": "CC BY 4.0", "licenseUrl": "https://example.org/license",
            }]), encoding="utf-8")
            with patch.object(prism, "ROOT", root):
                approved = prism.demo_approved_ids()
            data = {"events": attach([event(warning())]), "sourceStatus": [{"id": "tmd-open-warning"}]}
            self.assertNotIn("tmd-open-warning", approved)
            self.assertFalse(public_snapshot_valid(data, approved))

    def test_private_cached_title_cannot_merge_into_public_revision(self):
        clear_url = "https://example.org/item"
        new_stamp = prism.now()
        safe = {"id": "public", "license": "CC BY 4.0", "licenseUrl": "https://example.org/license",
                "releaseCleared": True}
        new = row("new", "public", clear_url, published=new_stamp, title="Public title")
        old = row("old", "private", clear_url, published=new_stamp, title="Private title")
        status = {"id": "public", "ok": True, "checked": new_stamp, "count": 1}
        original = {"articles": [old], "sourceStatus": []}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "sources.json").write_text(json.dumps([safe]), encoding="utf-8")
            with patch.object(prism, "ROOT", root), patch.object(prism, "DATA", root), \
                    patch.object(prism, "load", return_value=original), \
                    patch.object(prism, "fetch", return_value=([new], status)):
                snapshot = prism.ingest(release_only=True)
            self.assertEqual([a["sourceId"] for a in snapshot["articles"]], ["public"])
            self.assertEqual(snapshot["articles"][0]["revisions"], [])
            self.assertNotIn("Private title", (root / "snapshot.json").read_text(encoding="utf-8"))

    def test_ingest_never_polls_unapproved_or_disabled_in_release(self):
        safe = {"id": "public", "license": "CC BY 4.0", "licenseUrl": "https://example.org/license",
                "releaseCleared": True}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            statuses = {"id": "public", "ok": True, "checked": STAMP, "count": 0}
            (root / "sources.json").write_text(json.dumps([
                safe, {"id": "private"}, safe | {"id": "off", "disabled": True},
                safe | {"id": "research", "researchOnly": True},
            ]), encoding="utf-8")
            with patch.object(prism, "ROOT", root), patch.object(prism, "DATA", root), \
                    patch.object(prism, "fetch", return_value=([], statuses)) as fetch:
                snapshot = prism.ingest(release_only=True)
                fetch.assert_called_once_with(safe)
            self.assertEqual([s["id"] for s in snapshot["sourceStatus"]], ["public"])


class RelatedParityTests(unittest.TestCase):
    def test_top_brief_does_not_link_distinct_outages_on_semantic_score_alone(self):
        titles = [
            "Woolworths เครือค้าปลีกรายใหญ่ในออสเตรเลียต้องปิดระบบออนไลน์ทั้งหมด",
            "Standard Chartered ยอมรับว่าปิดระบบออนไลน์หลายประเทศสองวันเพราะถูกโจมตีไซเบอร์",
            "Woolworths ต้องปิดระบบออนไลน์ในออสเตรเลียหลังพบการเข้าถึงโดยไม่ได้รับอนุญาต",
        ]
        lexical = [prism.grams(title) for title in titles]
        matrix = np.array([[1,.878,.89],[.878,1,.88],[.89,.88,1]], dtype=np.float32)
        groups = engine._related_groups(matrix, [0,1,2],
            lambda i, j: engine._news_link_overlap(lexical[i], lexical[j]), 3)
        self.assertNotIn(1, groups[0])
        self.assertNotIn(0, groups[1])
        self.assertIn(2, groups[0])
        self.assertIn(0, groups[2])

    def test_candidate_scan_matches_exhaustive_index(self):
        rng = np.random.default_rng(123)
        for count in range(1, 35):
            membership = [x % 5 for x in range(count)]
            raw = rng.random((count, count), dtype=np.float32)
            raw[np.tril_indices(count,-1)] = raw.T[np.tril_indices(count,-1)]
            raw[0, -1] = raw[-1, 0] = engine.RELATED_THRESHOLD
            compatible = lambda a, b: abs(a-b) % 3 == 1
            related = [dict() for _ in range(5)]
            for a in range(count):
                for b in range(a+1, count):
                    i, j = membership[a], membership[b]
                    s = float(raw[a,b])
                    if i != j and s >= engine.RELATED_THRESHOLD and compatible(a,b):
                        related[j][i] = related[i][j] = max(s, related[i].get(j, 0))
            self.assertEqual(related, engine._related_groups(raw, membership, compatible, 5))


if __name__ == "__main__":
    unittest.main()
