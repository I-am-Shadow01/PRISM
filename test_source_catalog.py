import unittest
from urllib.error import HTTPError

import source_catalog as sc


class CatalogTests(unittest.TestCase):
    def test_checked_in_register_is_unique_and_not_release_manifest(self):
        rows = sc.load_catalog()
        self.assertGreaterEqual(len(rows), 30)
        self.assertEqual(len(rows), len({r["id"] for r in rows}))
        self.assertTrue(all("releaseCleared" not in row for row in rows))
        self.assertFalse(any("probe" in row for row in rows if row["state"] in {
            "auth-required", "do-not-ingest"
        }))

    def test_rss_uses_item_dates_not_last_build_date(self):
        rss = b"""<rss><channel><lastBuildDate>Tue, 8 Dec 2026 01:00:00 GMT</lastBuildDate>
          <item><pubDate>Mon, 7 Dec 2026 01:00:00 GMT</pubDate></item>
          <item><title>No timestamp</title></item></channel></rss>"""
        self.assertEqual(sc.inspect_response({"kind":"rss"}, rss, "application/rss+xml"),
                         {"records":2,"newestRecord":"2026-12-07T01:00:00+00:00"})

    def test_reject_html_bad_shape_and_dtd(self):
        for spec, data, mime in [
            ({"kind":"rss"}, b"<html/>", "text/html"),
            ({"kind":"rss"}, b"<html/>", "text/plain"),
            ({"kind":"rss"}, b"<!DOCTYPE rss><rss/>", "application/xml"),
            ({"kind":"json","path":"result.records"}, b'{"result":{"count":10}}', "application/json")
        ]:
            with self.subTest(mime=mime), self.assertRaises(ValueError):
                sc.inspect_response(spec, data, mime)
        self.assertIsNone(sc.inspect_response({"kind":"json"}, b'{"total":8}', "application/json")["records"])

    def test_no_redirect_or_retry_budget_and_no_automatic_promotion(self):
        def get(url):
            calls.append(url)
            if "test-one" in url:
                raise HTTPError(url, 302, "redirect", {}, None)
            return 200, b'{"data":[{"a":1}]}', "application/json"
        calls=[]
        delayed=[]
        rows=[{"id": ident,"state":"permission-hold","probe":{
            "url":url,"kind":"json","path":"data"}}
            for ident,url in [("one","https://test-one.example/a"),
                              ("two","https://test-one.example/b"),
                              ("three","https://test-two.example/a")]]
        out=sc.audit(rows,get,delayed.append)
        self.assertEqual(delayed,[1])
        self.assertEqual(len(calls),2)
        self.assertEqual([r["result"] for r in out],
                         ["http-error","host-budget-exhausted","parsed"])
        self.assertEqual(out[2]["state"],"permission-hold")


if __name__ == "__main__":
    unittest.main()
