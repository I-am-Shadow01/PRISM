import datetime as dt
import unittest
from unittest.mock import patch
import blognone_source as bn

CONFIG = {"url": bn.FEED, "type": "media", "id": "blognone-headlines",
          "releaseCleared": True, "licenseUrl": bn.LICENCE}
NOW = dt.datetime(2026,12,7,4,tzinfo=dt.timezone.utc)

def feed(*items):
    return ('<rss xmlns:dc="http://purl.org/dc/elements/1.1/"><channel>'
            + ''.join(items) + '</channel></rss>').encode()

def entry(url="https://www.blognone.com/node/1", author="writer",
          date="Mon, 07 Dec 2026 03:00:00 +0000"):
    return (f"<item><title>A &amp; B</title><link>{url}</link><dc:creator>{author}</dc:creator>"
            f"<pubDate>{date}</pubDate><description>third party image</description></item>")

class BlognoneTests(unittest.TestCase):
    def test_only_fresh_normal_rows_with_original_byline(self):
        rows = bn.parse(feed(entry(), entry(), entry("https://elsewhere.example/node/1"),
                             entry("https://www.blognone.com/node/2", ""),
                             entry("https://www.blognone.com/node/3", date="2026-11-01T12:00:00Z"),
                             entry("https://www.blognone.com/node/4", date="2026-12-08T12:00:00Z")), NOW, CONFIG)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["title"], "A & B")
        self.assertEqual(row["publisher"], "Blognone · writer")
        self.assertEqual(row["licenseUrl"], bn.LICENCE)
        self.assertNotIn("description", row)
        self.assertNotIn("summary", row)

    def test_modified_endpoint_does_not_fetch(self):
        with patch("prism.bounded_get") as network:
            rows, status = bn.fetch(dict(CONFIG,url="https://elsewhere.example"))
        network.assert_not_called()
        self.assertEqual(rows, [])
        self.assertFalse(status["ok"])

    def test_fetch_uses_one_attempt_and_reports_freshest(self):
        with patch("prism.now", return_value=NOW.isoformat()), patch(
            "prism.bounded_get", return_value=(feed(entry()), {})
        ) as network:
            rows, status = bn.fetch(CONFIG)
        self.assertTrue(status["ok"])
        self.assertEqual(status["count"], 1)
        self.assertEqual(status["lastPublished"], rows[0]["published"])
        self.assertEqual(network.call_args.kwargs["attempts"], 1)

    def test_rejects_expanding_xml(self):
        with self.assertRaises(ValueError):
            bn.parse(b'<!DOCTYPE rss [<!ENTITY sample "bad">]><rss/>', NOW, CONFIG)
