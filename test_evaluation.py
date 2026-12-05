"""Synthetic test fixtures exercise evaluation mechanics; never human evidence."""
import datetime as dt
import itertools
import random
import unittest
from copy import deepcopy

import evaluation as e


def article(i, day=7, url=None):
    return {"id": i, "title": "Fixture " + i, "url": url or "https://example.test/"+i,
            "published": f"2026-12-{day:02d}T00:00:00+00:00", "sourceId": "fixture"}


def setup():
    lock = e.make_lock({"articles":[article("old",4)]}, "2026-12-04T16:00:00+00:00", {"engine":"test"})
    candidate = {"updated":"2026-12-08T00:00:00+00:00",
                 "articles":[article(i) for i in "abcd"]}
    return lock, candidate


def annotated(frozen, name, role, labels):
    result = e.export_annotations(frozen,name,role)
    result["human"] = True  # test fixture only; no persisted or real annotation
    for row, (tier, group) in zip(result["rows"],labels):
        row.update(tier=tier,event=group)
        if role == "adjudicator":
            row["overlapsDevelopment"] = False
    return result


def event(i, tier, members, score):
    return {"id":i,"tier":tier,"sources":[{"id":m} for m in members],
            "score":score,"published":"2026-12-07T00:00:00+00:00",
            "minutes":1,"costSeconds":60,"fresh":True}


class EvaluationTests(unittest.TestCase):
    def test_date_disjoint_and_identity(self):
        lock,candidate = setup()
        self.assertEqual(lock["earliestTestDateICT"],"2026-12-07")
        candidate["articles"] += [article("old"),article("copy",url="https://example.test/old?utm_source=x"),
                                  article("early",6),article("future",9),
                                  {**article("unknown"),"published":None}]
        # Candidate duplicate canonical URLs must be refused.
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            e.freeze(lock,candidate,lock["code"])
        candidate["articles"].remove(candidate["articles"][4])
        frozen = e.freeze(lock,candidate,lock["code"])
        self.assertEqual([r["id"] for r in frozen["articles"]],list("abcd"))
        self.assertEqual(frozen["excluded"],{"developmentIdentity":1,"beforeTestWindow":1,
                                               "futureDate":1,"unknownDate":1})
        with self.assertRaisesRegex(ValueError,"Code changed"):
            e.freeze(lock,candidate,{})
        with self.assertRaisesRegex(ValueError,"No eligible"):
            e.freeze(lock,{**candidate,"articles":[article("tooearly",4)]},lock["code"])
        self.assertEqual(e.date("2026-12-06T17:00:00+00:00"),dt.date(2026,12,7))

    def test_tampering_and_blind_export(self):
        lock,candidate = setup()
        frozen = e.freeze(lock,candidate,lock["code"])
        template=e.export_annotations(frozen,"reviewer1","reviewer")
        self.assertNotIn("developmentReference",template)
        self.assertIsNone(template["human"])
        self.assertTrue(all(r["tier"] is None and "score" not in r for r in template["rows"]))
        with self.assertRaisesRegex(ValueError,"attestation"):
            e.import_annotations(frozen,template,"reviewer")
        labels = annotated(frozen,"r","reviewer",[("A","x")]*4)
        labels["rows"][0]["title"]="tampered"
        with self.assertRaisesRegex(ValueError,"metadata"):
            e.import_annotations(frozen,labels,"reviewer")
        frozen["articles"][0]["title"]="tampered"
        with self.assertRaisesRegex(ValueError,"hash mismatch"):
            e.export_annotations(frozen,"r","reviewer")

    def test_pairwise_contingency_matches_exhaustive(self):
        rng=random.Random(19)
        for n in range(16):
            for _ in range(20):
                gold={i:rng.randrange(4) for i in range(n)}
                pred={i:rng.randrange(4) for i in range(n)}
                actual=[(gold[i]==gold[j],pred[i]==pred[j]) for i,j in itertools.combinations(gold,2)]
                counts=e.pairwise(gold,pred)
                for key, pair in {"tp":(True,True),"fp":(False,True),"fn":(True,False),"tn":(False,False)}.items():
                    self.assertEqual(counts[key],actual.count(pair))
        self.assertEqual(e.pairwise({"a":0,"b":0},{"a":0,"b":1})["f1"],0)
        self.assertIsNone(e.pairwise({"a":0},{"a":0})["f1"])

    def test_classification_false_suppression(self):
        report=e.classification(dict(a="A",b="A",c="B",d="C"),dict(a="C",b="A",c="C",d="C"))
        self.assertEqual(report["falseSuppression"],{"AtoC":1,"A":2,"AtoCRate":.5,
                                                    "ABtoC":2,"AB":3,"ABtoCRate":2/3})
        self.assertEqual(report["perClass"]["B"]["f1"],0)
        self.assertIsNone(e.classification({}, {})["macroF1"])

    def test_duplicate_rank_credit_and_empty_denominator(self):
        labels={"a":{"tier":"A","event":"x"},"b":{"tier":"A","event":"x"},
                "c":{"tier":"B","event":"y"},"d":{"tier":"C","event":"z"}}
        events=[event("a","A",["a"],100),event("b","A",["b"],90),event("c","B",["c"],50)]
        ranked=e.ranking(events,labels,3)
        self.assertAlmostEqual(ranked["dcg"],7+1/2)
        self.assertLess(ranked["ndcg"],1)
        self.assertEqual(ranked["importantCoverage"],1)
        self.assertIsNone(e.ranking([],{},5)["ndcg"])

    def test_full_report_with_adjudication_and_overlap(self):
        lock,candidate=setup()
        frozen=e.freeze(lock,candidate,lock["code"])
        r1=annotated(frozen,"r1","reviewer",[("A","x"),("A","x"),("B","y"),("C","z")])
        r2=annotated(frozen,"r2","reviewer",[("A","q"),("A","q"),("B","r"),("C","s")])
        final=annotated(frozen,"r3","adjudicator",[("A","x"),("A","x"),("B","y"),("C","z")])
        events=[event("a","A",["a","c"],80),event("b","C",["b"],10),event("d","C",["d"],5)]
        pred=e.seal({"kind":"prism-eval-predictions-v1","snapshotSha256":frozen["sha256"],
                     "code":frozen["code"],"methods":{"semantic":events,"lexical":events}})
        report=e.evaluate_predictions(frozen,pred,r1,r2,final)
        method=report["methods"]["semantic"]
        self.assertEqual(report["reviewerAgreement"]["event"]["kappa"],1)
        self.assertEqual(method["clustering"]["fp"],1)
        self.assertEqual(method["clustering"]["fn"],1)
        self.assertEqual(method["classification"]["falseSuppression"]["AtoCRate"],.5)
        self.assertLessEqual(method["briefs"]["3"]["score"]["costSeconds"],180)
        final["rows"][0]["overlapsDevelopment"]=True
        report=e.evaluate_predictions(frozen,pred,r1,r2,final)
        self.assertEqual(report["nExcludedDevelopmentEvent"],2)
        self.assertEqual(report["methods"]["semantic"]["classification"]["n"],2)
        with self.assertRaisesRegex(ValueError,"distinct"):
            e.evaluate_predictions(frozen,pred,r1,r1,final)
        bad=deepcopy(pred)
        bad["methods"]["semantic"]=bad["methods"]["semantic"][:-1]
        bad=e.seal({k:v for k,v in bad.items() if k!="sha256"})
        with self.assertRaisesRegex(ValueError,"entire frozen"):
            e.evaluate_predictions(frozen,bad,r1,r2,final)


if __name__ == "__main__":
    unittest.main()
