import unittest
from score_evidence_test import CASES, METHODS, report


def packet(group, fast=True):
    rows = []
    for i, cid in enumerate(CASES):
        method = METHODS[group ^ i]
        rows.append({"case": cid, "method": method, "elapsedMs": 30000 if method == "prism" and fast else 60000,
                     "answerCorrect": True, "sourceCorrect": True, "complete": True})
    return {"protocol": "prism-evidence-v1", "participant": str(group), "group": group, "observations": rows}


class EvidenceScoreTests(unittest.TestCase):
    def test_empty_small_and_unbalanced_never_pass(self):
        for packets in [[], [packet(0)], [packet(g) for g in range(3)]]:
            self.assertEqual(report(packets)["pilotGate"], "insufficient-balanced-results")

    def test_passing_synthetic_inputs_do_not_represent_people(self):
        self.assertEqual(report([packet(g) for g in range(4)])["pilotGate"], "pass")

    def test_equal_speed_and_wrong_answer_cannot_pass(self):
        self.assertEqual(report([packet(g, fast=False) for g in range(4)])["pilotGate"], "not-passed")
        rows = [packet(g) for g in range(4)]
        rows[0]["observations"][0].update(sourceCorrect=False, complete=False, elapsedMs=5)
        result = report(rows)
        self.assertEqual(result["pilotGate"], "not-passed")
        self.assertEqual(result["methods"]["prism"]["correctWithSource"], 3)

    def test_reject_repeated_participant(self):
        with self.assertRaises(ValueError):
            report([packet(0), packet(0)])
