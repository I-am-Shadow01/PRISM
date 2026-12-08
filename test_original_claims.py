import datetime as dt
import unittest
from unittest.mock import Mock
from xml.sax.saxutils import escape

import original_claims as o


HEADLINE = "Meta ปิดบัญชีวัยรุ่นต่ำ 16 ปีในออสเตรเลีย Instagram ๑ ล้านบัญชี, Facebook 4.7 แสน"
REPORT_URL = "https://about.fb.com/news/2026/12/example-report/"
REPORT = """
<p>As of 30 November 2026, we removed access to 14,000
accounts across Facebook and Instagram in Australia assessed to belong to people under 16.</p>
<table><tr><th>Platform</th><th>Number of accounts for which access was removed</th></tr>
<tr><td>Instagram</td><td><b>8,500</b></td></tr><tr><td>Facebook</td><td>5,500</td></tr>
<tr><td>Total</td><td>14,000</td></tr></table>"""


def item(report=REPORT, url=REPORT_URL):
    return f"""<item><title>Meta compliance with Australia’s social media age rules</title>
<link>{escape(url)}</link><pubDate>Mon, 07 Dec 2026 03:33:51 +0000</pubDate>
<content:encoded>{escape(report)}</content:encoded></item>"""


def rss(*items):
    return ("""<rss xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel><link>https://about.fb.com/news/</link>""" + "".join(items) + "</channel></rss>").encode()


def news(stamp="2026-12-07T01:54:00+00:00", headline=HEADLINE):
    return {"sourceId": "blognone-headlines", "title": headline, "published": stamp,
            "url": "https://www.blognone.com/node/123"}


class OriginalClaimsTests(unittest.TestCase):
    def test_values_are_derived_and_attributed(self):
        row = news()
        fetch = Mock(return_value=(rss(item()), {}))
        o.check([row], fetch)
        fetch.assert_called_once()
        self.assertEqual(fetch.call_args.args[0], o.META_FEED)
        self.assertEqual(row["originalCheck"], {
            "kind": "meta-au-account-counts", "status": "source-compared",
            "url": REPORT_URL, "asOf": "2026-11-30",
            "headlineCounts": {"Instagram": 1000000, "Facebook": 470000},
            "counts": {"instagram": 8500, "facebook": 5500, "total": 14000},
        })

    def test_off_topic_unrelated_and_malformed_headlines_do_not_fetch(self):
        fetch = Mock()
        rows = [news(headline=HEADLINE.replace("ออสเตรเลีย", "ญี่ปุ่น")),
                news(headline=HEADLINE.replace("4.7 แสน", "4,7000")),
                news(headline=HEADLINE.replace("ปิด", "เปิด"))]
        o.check(rows, fetch)
        fetch.assert_not_called()

    def test_old_ambiguous_and_failed_are_not_results(self):
        old, current, failed = news("2026-11-01T00:00:00+00:00"), news(), news()
        o.check([old, current], Mock(return_value=(rss(item(),item(
            url="https://about.fb.com/news/2026/12/other-report/")), {})))
        o.check([failed], Mock(side_effect=OSError("offline")))
        for row, state in [(old, "no-matching-record"), (current, "ambiguous"), (failed, "source-unavailable")]:
            self.assertEqual(row["originalCheck"]["status"], state)
            self.assertNotIn("counts", row["originalCheck"])

    def test_invalid_numbers_mismatched_sum_and_nonofficial_urls_rejected(self):
        broken_total = item(REPORT.replace("<td>14,000</td>", "<td>14,001</td>"))
        mismatched_units = item(REPORT.replace("Number of accounts", "Number of people"))
        wrong_host = item(url="https://about.fb.com.example/news/2026/12/example-report/")
        in_script = item("<script>" + REPORT + "</script>")
        missing_cutoff = item(REPORT.replace("As of 30 November 2026,", "This month,"))
        self.assertEqual(o.parse_meta(rss(broken_total, mismatched_units, wrong_host, in_script, missing_cutoff)), [])

    def test_doctype_and_wrong_channel_rejected(self):
        with self.assertRaises(ValueError):
            o.parse_meta(b"<!DOCTYPE rss [<!ENTITY x 'test'>]>" + rss(item()))
        with self.assertRaises(ValueError):
            o.parse_meta(rss(item()).replace(b"https://about.fb.com/news/</link>",
                                            b"https://example.net/</link>"))

    def test_sqlite_confirms_a_version_date_not_authorship(self):
        title = "ผู้สร้าง SQLite ระบุเวอร์ชัน 3.54.1 เป็นเวอร์ชันสุดท้ายที่เขียนด้วยมนุษย์"
        row = news(headline=title)
        page = b"""<title>SQLite Release 3.54.1 On 2026-10-16</title>
<h2>SQLite Release 3.54.1 On 2026-10-16</h2>
<p>Prior changes from version 3.54.0 (2026-10-09)</p>"""
        url = "https://www.sqlite.org/releaselog/3_54_1.html"
        fetch = Mock(return_value=(page, {}))
        o.check([row], fetch)
        fetch.assert_called_once()
        self.assertEqual(fetch.call_args.args[0], url)
        self.assertEqual(row["originalCheck"], {"kind": "sqlite-release-date",
            "status": "source-compared", "version": "3.54.1",
            "releasedOn": "2026-10-16", "url": url})
        unverifiable = news(headline=title.replace("3.54.1", "3.54.7"))
        o.check([unverifiable], fetch)
        self.assertEqual(unverifiable["originalCheck"]["status"], "no-matching-record")
