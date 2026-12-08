import datetime as dt
import unittest
from unittest.mock import Mock
from official_records import bank, culture, BANK_INDEX, MFA, UNESCO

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
        result = bank(dt.date(2026, 12, 7), f)
        self.assertEqual(result, {"url": BANK_URL, "publishedOn": "2026-12-07"})
        self.assertIsNone(bank(dt.date(2026, 12, 20), f))
        hostile = fetcher({BANK_INDEX: LIST.replace("www.sc.com", "www.sc.com.attacker.invalid")})
        self.assertIsNone(bank(dt.date(2026, 12, 7), hostile))
        hostile.assert_called_once()

    def test_heritage_requires_two_documents_to_agree_about_decision(self):
        f = fetcher({UNESCO: REGISTER, MFA: STATEMENT})
        self.assertEqual(culture(dt.date(2026, 12, 4), f)["sessionNumber"], 21)
        f = fetcher({UNESCO: REGISTER, MFA: STATEMENT.replace("21st", "20th")})
        self.assertIsNone(culture(dt.date(2026, 12, 4), f))
