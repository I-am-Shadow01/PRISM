import unittest
import itertools
import random
import datetime as dt
from serve import current_data
from engine import tier_from_scores
from prism import canonical,parse_date,grams,cosine,cluster,brief,classify,safe_url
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
            data={"sourceStatus":[{"id":"tmd","ok":True,"lastPublished":now.isoformat()}],"events":[{"score":90,"published":now.isoformat(),"sources":[{"sourceId":"tmd","published":now.isoformat(),"alert":{"state":"active","expires":expiry,"checked":checked}}]}]}
            e=current_data(data,now)["events"][0]
            self.assertEqual(e["sources"][0]["alert"]["state"],expected)
            self.assertEqual(e["fresh"],expected=="active")
if __name__=="__main__": unittest.main()

