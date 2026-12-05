from unittest.mock import patch
from django.test import SimpleTestCase

from benchmark.services.evaluation_router import get_evaluation_strategy
from benchmark.utils.task_classifier import classify_prompt_detailed


@patch.dict("os.environ", {"CLASSIFIER_MODE": "rules"})
class FiveDomainClassifierTests(SimpleTestCase):
    def assert_domain(self, prompt, expected):
        result = classify_prompt_detailed(prompt)
        self.assertTrue(result.supported)
        self.assertEqual(result.domain, expected)

    def test_coding(self):
        self.assert_domain("Write a Python function to check whether a number is prime.", "coding")

    def test_reasoning(self):
        self.assert_domain("Solve this logic puzzle and explain what can be concluded.", "reasoning")

    def test_factual(self):
        self.assert_domain("What is Kubernetes and what is its purpose?", "factual")

    def test_writing(self):
        self.assert_domain("Write an essay of 500 words about cloud computing in a balanced tone.", "writing")

    def test_data(self):
        self.assert_domain("Analyse this dataset and calculate the mean and standard deviation.", "data")

    def test_unrelated_prompt_is_rejected(self):
        result = classify_prompt_detailed("Tell me a joke")
        self.assertFalse(result.supported)
        self.assertEqual(result.domain, "unsupported")

    def test_every_supported_domain_has_evaluation_strategy(self):
        for domain in ("coding", "reasoning", "factual", "writing", "data"):
            self.assertTrue(get_evaluation_strategy(domain))

@patch.dict("os.environ", {"CLASSIFIER_MODE": "rules"})
class ExpandedIntentClassificationTests(SimpleTestCase):
    def test_varied_prompts(self):
        examples = {
            'coding': [
                'Write a code for palindrome',
                'Check whether a number is prime using Python',
                'Create a login system using Django',
                'My JavaScript function is not working. Fix it.',
                'Implement binary search',
                'Reverse a string without built-in functions',
                'Build a REST API for employee management',
                'Optimize the following SQL query',
                'Generate a Fibonacci sequence in Java',
                'Why does this Python code throw an error?',
            ],
            'factual': [
                'Tell me about serializers in Python programming',
                'Explain Kubernetes architecture',
                'What is Kubernetes and what is its purpose?',
            ],
            'reasoning': [
                'Find the missing number in a sequence',
                'Solve this logic puzzle and explain what can be concluded.',
            ],
            'data': [
                'Compare sales performance across months',
                'Analyse this dataset and calculate the mean and standard deviation.',
            ],
            'writing': [
                'Write a detailed article on cybersecurity',
                'Write an essay of 500 words about cloud computing in a balanced tone.',
            ],
            'unsupported': ['Tell me a joke'],
        }
        for domain, prompts in examples.items():
            for prompt in prompts:
                with self.subTest(prompt=prompt):
                    self.assertEqual(classify_prompt_detailed(prompt).domain, domain)

@patch.dict("os.environ", {"CLASSIFIER_MODE": "rules"})
class CrossDomainCoverageTests(SimpleTestCase):
    def test_extended_domain_coverage(self):
        cases = {
            'coding': [
                'Write a code for palindrome',
                'Implement binary search',
                'Build a REST API for employees',
            ],
            'reasoning': [
                'Find the missing number in a sequence',
                'A train travels 120 km in 2 hours. Calculate its speed',
                'Solve this logic puzzle',
            ],
            'factual': [
                'Explain Kubernetes architecture',
                'What is photosynthesis?',
                'Tell me about serializers in Python programming',
                'How does cloud computing work?',
            ],
            'writing': [
                'Write a detailed article on cybersecurity',
                'Draft a literature review about artificial intelligence',
                'Write a report on renewable energy',
            ],
            'data': [
                'Compare sales performance across months',
                'Analyse this dataset and calculate the mean',
                'Forecast sales from this data',
            ],
            'unsupported': ['Tell me a joke', 'hello'],
        }
        for expected, prompts in cases.items():
            for prompt in prompts:
                with self.subTest(prompt=prompt):
                    self.assertEqual(classify_prompt_detailed(prompt).domain, expected)
