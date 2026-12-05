import unittest
import itertools
import random
import datetime as dt
from unittest.mock import patch
from serve import current_data
from engine import tier_from_scores
from prism import canonical,parse_date,grams,cosine,cluster,brief,classify,safe_url,fetch_tmd_open
class Tests(unittest.TestCase):
    def test_url(self):
        self.assertEqual(canonical("https://x.test/a/?utm_source=abc&id=1#x"),"https://x.test/a?id=1")
        self.assertFalse(safe_url("javascript:alert(1)"))
    def test_date(self):
        self.assertEqual(parse_date("Fri, 04 Dec 2026 12:00:00 +0700"),"2026-12-04T05:00:00+00:00")
        self.assertIsNone(parse_date("2026-12-04"))
    def test_similarity(self):
        self.assertAlmostEqual(cosine(grams("ข่าวน้ำท่วม"),grams("ข่าวน้ำท่วม")),1)
        self.assertEqual(cosine(grams(""),grams("ข่าว")),0)
    def test_cluster(self):
        a={"id":"a","title":"ประกาศเตือนภัยน้ำท่วมฉับพลัน","published":"2026-12-04T05:00:00+00:00"}
        b={**a,"id":"b"}
        c={**a,"id":"c","published":"2026-12-01T05:00:00+00:00"}
        self.assertEqual(sorted(len(e["sources"]) for e in cluster([a,b,c])),[1,2])
    def test_attention(self):
        events=[{"tier":"C","score":1000,"minutes":1},{"tier":"A","score":11,"minutes":2},{"tier":"B","score":7,"minutes":1},{"tier":"B","score":6,"minutes":1}]
        self.assertEqual(sum(x["score"] for x in brief(events,2)),13)
        self.assertEqual(brief(events,0),[])
    def test_abstain(self):
        self.assertEqual(classify("XYZ")[0],"B")
    def test_semantic_abstention(self):
        self.assertEqual(tier_from_scores([.8,.79,.81])[0],"A")
        self.assertEqual(tier_from_scores([.65,.7,.8])[0],"C")
    def test_knapsack_against_exhaustive(self):
        rng=random.Random(19)
        for _ in range(50):
            rows=[{"id":i,"tier":rng.choice("ABC"),"fresh":rng.choice([True,True,False]),"minutes":1,"costSeconds":rng.randrange(15,120),"score":rng.randrange(1,100)} for i in range(8)]
            allowed=[e for e in rows if e["fresh"] and e["tier"]!="C"]
            budget=rng.randrange(1,4)
            feasible=[s for n in range(len(allowed)+1) for s in itertools.combinations(allowed,n) if sum(e["costSeconds"] for e in s)<=budget*60]
            result=brief(rows,budget)
            self.assertEqual(sum(e["score"] for e in result),max(sum(e["score"] for e in s) for s in feasible))
            self.assertLessEqual(sum(e["costSeconds"] for e in result),budget*60)
            self.assertEqual(len(result),len({e["id"] for e in result}))
    def test_alert_expiry_at_serve(self):
        now=dt.datetime(2026,12,4,16,tzinfo=dt.timezone.utc)
        for expiry,checked,expected in [("2026-12-04T15:59:00+00:00","2026-12-04T15:58:00+00:00","expired"),("2026-12-05T00:00:00+00:00","2026-12-04T15:00:00+00:00","unknown"),("2026-12-05T00:00:00+00:00","2026-12-04T15:59:00+00:00","active")]:
            data={"sourceStatus":[{"id":"tmd","ok":True,"lastPublished":now.isoformat()}],"events":[{"score":90,"published":now.isoformat(),"sources":[{"sourceId":"tmd","published":now.isoformat(),"alert":{"state":"active","status":"Actual","messageType":"Alert","effective":"2026-12-04T14:00:00+00:00","expires":expiry,"checked":checked}}]}]}
            e=current_data(data,now)["events"][0]
            self.assertEqual(e["sources"][0]["alert"]["state"],expected)
            self.assertEqual(e["fresh"],expected=="active")
    def test_scheduled_alert_is_fresh_and_briefed(self):
        now=dt.datetime(2026,12,6,3,tzinfo=dt.timezone.utc)
        iso=lambda h:(now+dt.timedelta(hours=h)).isoformat()
        alert={"state":"scheduled","effective":iso(2),"expires":iso(6),"checked":iso(0),
               "status":"Actual","messageType":"Alert","identifier":"W2","sender":"TMD",
               "sent":iso(0)}
        data={"sourceStatus":[{"id":"tmd-open-warning","ok":True,"checked":iso(0),"lastPublished":iso(0)}],
              "events":[{"id":"e1","tier":"A","score":120,"published":iso(0),"costSeconds":60,
                         "sources":[{"sourceId":"tmd-open-warning","published":iso(0),"alert":alert}]}]}
        event=current_data(data,now)["events"][0]
        self.assertEqual(event["sources"][0]["alert"]["state"],"scheduled")
        self.assertTrue(event["fresh"])
        self.assertEqual([e["id"] for e in brief(data["events"],5)],["e1"])
    def test_date_colon_offset(self):
        self.assertEqual(parse_date("Sat, 05 Dec 2026 16:30:52 +07:00"),"2026-12-05T09:30:52+00:00")
        self.assertEqual(parse_date("2026-12-05 22:13:56"),"2026-12-05T15:13:56+00:00")
    def test_tmd_open_warning_adapter(self):
        source={"id":"tmd-open-warning","publisher":"TMD","type":"government",
                "url":"https://data.tmd.go.th/api/WeatherWarningNews/v2/?uid=demo&ukey=demokey&format=json",
                "method":"TMD-OPEN-DATA","dataset":"WeatherWarningNews"}
        payload={"header":{"lastBuildDate":"2026-12-05 22:00:00"},
                 "Warnings":{"Warning":[{"IssueNo":"W1","EffectStartDate":"2026-12-05T20:00:00+07:00",
                    "EffectEndDate":"2026-12-06T06:00:00+07:00","AnnounceDate":"2026-12-05T19:00:00+07:00",
                    "HeadlineThai":"เตือนภัยฝนตกหนัก","WebUrlThai":"https://www.tmd.go.th/warning/1"}]}}
        with patch("prism.json_get",return_value=payload):
            articles,status=fetch_tmd_open(source)
        self.assertTrue(status["ok"])
        self.assertTrue(status["releaseCleared"])
        self.assertEqual(len(articles),1)
        self.assertEqual(articles[0]["title"],"เตือนภัยฝนตกหนัก")
        self.assertIn(articles[0]["alert"]["state"],("active","scheduled","expired"))
        self.assertEqual(articles[0]["alert"]["identifier"],"W1")
    def test_tmd_open_empty_warning_is_ok(self):
        source={"id":"tmd-open-warning","publisher":"TMD","type":"government",
                "url":"https://data.tmd.go.th/api/WeatherWarningNews/v2/?uid=demo&ukey=demokey&format=json",
                "method":"TMD-OPEN-DATA","dataset":"WeatherWarningNews"}
        with patch("prism.json_get",return_value={"header":{"lastBuildDate":"2026-12-05 22:00:00"},"Warnings":{}}):
            articles,status=fetch_tmd_open(source)
        self.assertEqual(articles,[])
        self.assertTrue(status["ok"])
        self.assertTrue(status["empty"])
if __name__=="__main__": unittest.main()
