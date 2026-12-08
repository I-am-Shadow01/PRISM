import unittest
from unittest.mock import Mock
from official_records import bank, culture, BANK_INDEX, MFA, UNESCO, YOUTUBE, check, youtube

BANK_URL = "https://www.sc.com/en/press-release/retail-online-mobile-banking-service-update/"
NOTE = """<h1>An update on recent disruption to mobile and online banking</h1>
<p>7 Dec 2026</p><p>unusual but limited activity. Measures temporarily suspend internet and mobile banking services in a number of markets. We are progressively restoring services.</p>"""
LIST = "<a href='" + BANK_URL + "'>An update on recent disruption to mobile and online banking</a>"
REGISTER = """<h1>Chud Thai</h1><p>Thailand. Inscribed in 2026 (21.COM) on the Representative List</p>"""
STATEMENT = """<h1>Chud Thai</h1><p>Representative List of the Intangible Cultural Heritage.
The decision was made during the 21st session of the Intergovernmental Committee, held on 2 December 2026 in Xiamen.</p>"""


def fetcher(mapping):
    def fetch(url, *_args, **_kwargs):
        return mapping[url].encode(), {}
    return Mock(side_effect=fetch)


class TestOfficialRecords(unittest.TestCase):
    def test_bank_discovers_only_approved_press_links_and_respects_recency(self):
        f = fetcher({BANK_INDEX: LIST, BANK_URL: NOTE})
        result = bank(f)
        self.assertEqual(result, {"url": BANK_URL, "publishedOn": "2026-12-07"})
        hostile = fetcher({BANK_INDEX: LIST.replace("www.sc.com", "www.sc.com.attacker.invalid")})
        self.assertIsNone(bank(hostile))
        hostile.assert_called_once()

    def test_heritage_requires_two_documents_to_agree_about_decision(self):
        f = fetcher({UNESCO: REGISTER, MFA: STATEMENT})
        self.assertEqual(culture(f)["sessionNumber"], 21)
        f = fetcher({UNESCO: REGISTER, MFA: STATEMENT.replace("21st", "20th")})
        self.assertIsNone(culture(f))

    def test_old_candidate_does_not_poison_the_same_provider_for_newer_story(self):
        rows = [{"sourceId": "blognone-headlines", "title": "Standard Chartered ปิดออนไลน์",
                 "published": stamp} for stamp in ("2026-11-01", "2026-12-07")]
        f = fetcher({BANK_INDEX: LIST, BANK_URL: NOTE})
        check(rows, f)
        self.assertEqual(f.call_count, 2)
        self.assertEqual([r["originalCheck"]["status"] for r in rows],
                         ["no-matching-record", "source-compared"])

    def test_youtube_verifies_only_fully_ai_subscription_policy(self):
        prefix = "<p>Waleed Diab Global Head</p><p>Dec 04, 2026</p>"
        phrase = "currently rolling out changes to exclude tracks that are fully AI from subscription payouts"
        body = "<h2>Subscription payouts favor human artists</h2><p>We are " + phrase + ".</p>"
        suffix = "<h2>Discovery that puts artists first</h2>"
        row = {"sourceId": "blognone-headlines", "title": "YouTube เตรียมยกเลิกการจ่ายเงินส่วนแบ่งให้เพลงที่สร้างจาก AI",
               "published": "2026-12-07"}
        future = dict(row, published="2026-12-03")
        old = dict(row, published="2026-12-22")
        f = fetcher({YOUTUBE: prefix + body + suffix})
        check([old, future, row], f)
        self.assertEqual(row["originalCheck"], {"kind": "youtube-music-payout", "status": "source-compared",
                                                "url": YOUTUBE, "publishedOn": "2026-12-04"})
        self.assertEqual([x["originalCheck"]["status"] for x in (old, future)], ["no-matching-record"] * 2)
        f.assert_called_once()
        for invalid in (body.replace("subscription payouts.", "advertising revenue."),
                        "<p>A partner said: " + phrase + "</p>"):
            self.assertIsNone(youtube(fetcher({YOUTUBE: prefix + invalid + suffix})))
