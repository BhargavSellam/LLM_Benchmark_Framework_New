from django.test import SimpleTestCase

from benchmark.services.evaluation import (
    exact_match, token_f1, numerical_match, evaluate_response
)


class EvaluationAlgorithmTests(SimpleTestCase):
    def test_exact_match_normalises_case_and_punctuation(self):
        self.assertEqual(exact_match("Mars.", "mars"), 1.0)

    def test_numeric_match(self):
        self.assertEqual(numerical_match("The answer is 60 km/h", "60 km/h"), 1.0)

    def test_token_f1_is_bounded(self):
        score = token_f1("central processing unit", "Central Processing Unit")
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 1.0)

    def test_coding_is_not_scored_without_tests(self):
        result = evaluate_response("Coding", "def f(): pass", "A correct function", "Functional/code correctness")
        self.assertFalse(result["ready_for_formal_use"])
        self.assertIsNone(result["score"])
