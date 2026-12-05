import os
from unittest.mock import patch
from django.test import SimpleTestCase
from benchmark.utils.task_classifier import ClassificationResult, classify_prompt_detailed

class PrimaryClassifierTests(SimpleTestCase):
    @patch.dict(os.environ, {"CLASSIFIER_MODE": "llm", "OPENAI_API_KEY": "test-key"})
    @patch("benchmark.utils.task_classifier._llm_classify")
    def test_llm_primary_used_for_sequence(self, classify):
        classify.return_value = ClassificationResult("reasoning", 0.75, "LLM test", True)
        result = classify_prompt_detailed("Can you figure out the next value: 1, 4, 9, 16, 25, ?")
        self.assertEqual(result.domain, "reasoning")
        classify.assert_called_once()

    @patch.dict(os.environ, {"CLASSIFIER_MODE": "llm", "OPENAI_API_KEY": "test-key"})
    @patch("benchmark.utils.task_classifier._llm_classify", return_value=None)
    def test_rules_fallback_for_machines(self, classify):
        result = classify_prompt_detailed("If five machines make five items in five minutes, how long would 100 machines take to make 100 items?")
        self.assertEqual(result.domain, "reasoning")
        self.assertTrue(result.supported)

    @patch.dict(os.environ, {"CLASSIFIER_MODE": "llm", "OPENAI_API_KEY": "test-key"})
    @patch("benchmark.utils.task_classifier._llm_classify")
    def test_llm_unsupported(self, classify):
        classify.return_value = ClassificationResult("unsupported", 0.75, "LLM test", False)
        result = classify_prompt_detailed("Do a thing with this concept please")
        self.assertFalse(result.supported)
