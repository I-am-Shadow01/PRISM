import copy
import unittest

from evidence_ledger import update

SID = "blognone-headlines"
AID = "0123456789abcdeffedc"
KEY = "claim-" + AID
APPROVED = {SID}


def snapshot(day=8, version="3.54.1", date="2026-10-16", include=True, hour=1):
    proof = {"kind": "sqlite-release-date", "status": "source-compared",
             "version": version, "releasedOn": date,
             "url": "https://www.sqlite.org/releaselog/" + version.replace(".", "_") + ".html"}
    rows = [{"id": AID, "sourceId": SID, "url": "https://www.blognone.com/node/152337",
             "title": "SQLite release", "summary": "DO NOT RETAIN", "originalCheck": proof}]
    return {"updated": f"2026-12-{day:02d}T{hour:02d}:00:00+00:00",
            "sourceStatus": [{"id": SID}], "events": [{"sources": rows, "title": "SQLite release"}] if include else []}


class EvidenceLedgerTests(unittest.TestCase):
    def test_repeated_refresh_only_touches_last_seen(self):
        first = update(snapshot(), {}, APPROVED)
        second = update(snapshot(hour=2), first, APPROVED)
        record = second["entries"][KEY]
        self.assertEqual(record["firstSeen"], first["updated"])
        self.assertEqual(record["lastSeen"], second["updated"])
        self.assertEqual(record["previous"], [])
        self.assertNotIn("summary", record["proof"]["sources"][0])
        self.assertEqual(second["active"], [KEY])

    def test_changed_fact_keeps_previous_proof(self):
        first = update(snapshot(), {}, APPROVED)
        second = update(snapshot(day=9, date="2026-10-17"), first, APPROVED)
        record = second["entries"][KEY]
        self.assertEqual(record["previous"][0]["proof"]["sources"][0]["originalCheck"]["releasedOn"], "2026-10-16")
        self.assertEqual(record["proof"]["sources"][0]["originalCheck"]["releasedOn"], "2026-10-17")

    def test_failed_recheck_is_not_current_and_does_not_erase_previous(self):
        first = update(snapshot(), {}, APPROVED)
        pending = snapshot(day=9)
        pending["events"][0]["sources"][0]["originalCheck"] = {"status": "source-unavailable"}
        next_release = update(pending, first, APPROVED)
        self.assertEqual(next_release["coverage"]["unresolved"], 1)
        self.assertEqual(next_release["active"], [])
        self.assertEqual(next_release["entries"][KEY]["lastSeen"], first["updated"])

    def test_expiry_and_revocation(self):
        first = update(snapshot(), {}, APPROVED)
        fresh = {"updated": "2027-01-09T00:00:00+00:00", "sourceStatus": [], "events": []}
        self.assertEqual(update(fresh, first, APPROVED)["entries"], {})
        fresh["updated"] = "2026-12-09T00:00:00+00:00"
        self.assertEqual(update(fresh, first, set())["entries"], {})

    def test_out_of_order_rejected(self):
        first = update(snapshot(day=9), {}, APPROVED)
        with self.assertRaises(ValueError):
            update(snapshot(), first, APPROVED)

    def test_wrong_source_or_version_url_never_published(self):
        bad = copy.deepcopy(snapshot())
        check = bad["events"][0]["sources"][0]["originalCheck"]
        check["url"] = "https://www.sqlite.org/releaselog/3_44_1.html"
        got = update(bad, {}, APPROVED)
        self.assertFalse(got["entries"])
        self.assertEqual(got["coverage"]["unresolved"], 1)
