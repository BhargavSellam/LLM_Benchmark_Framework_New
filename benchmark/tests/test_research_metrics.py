import unittest
from benchmark.services.research_metrics import verify, paired_statistics
from benchmark.services.judge_evaluator import _validate_scores

class ResearchMetricsTests(unittest.TestCase):
    def test_numeric(self):
        self.assertEqual(verify('4.01',{'verification':'numeric','expected':4,'tolerance':.02})['score'],100)
        self.assertIsNone(verify('unknown',{'verification':'numeric','expected':4})['score'])
    def test_no_reference(self):
        self.assertIsNone(verify('answer',{})['score'])
    def test_exact(self):
        self.assertEqual(verify(' Paris ',{'verification':'exact','expected':'paris'})['score'],100)
    def test_bad_judge(self):
        with self.assertRaises(ValueError): _validate_scores({'responses':{'A':{}}},['A'])
    def test_pairing(self):
        rows=[{'task':str(i),'model':m,'quality':v+i} for i in range(8) for m,v in [('a',80),('b',70),('c',60)]]
        r=paired_statistics(rows)
        self.assertEqual(r['matched_tasks'],8)
        self.assertEqual(len(r['pairs']),3)
        self.assertTrue(all(p['holm_p']>=p['p'] for p in r['pairs']))
