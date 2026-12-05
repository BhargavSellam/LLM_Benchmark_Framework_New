from django.test import TestCase, SimpleTestCase
from benchmark.prompts.judge_prompt import RUBRIC
from benchmark.services.judge_evaluator import _validate_scores

class V5Tests(TestCase):
    def test_playground_has_no_manual_judges_or_reference(self):
        response = self.client.get('/')
        self.assertContains(response, 'Compare Models')
        self.assertNotContains(response, 'name="judges"')
        self.assertNotContains(response, 'name="expected"')
    def test_empty_dashboard_and_history(self):
        self.assertContains(self.client.get('/dashboard/'), 'No results yet')
        self.assertContains(self.client.get('/history/'), 'No experiments yet')

class FeedbackTests(SimpleTestCase):
    def test_structured_feedback_preserved(self):
        row = dict.fromkeys(RUBRIC, 4)
        row.update(reason='Incomplete', missing_requirements=['Example'], criterion_reasons={'completeness':'Example absent'})
        scores = _validate_scores({'responses':{'A':row}}, ['A'])['A']
        self.assertEqual(scores['missing_requirements'], ['Example'])
        self.assertEqual(scores['quality_percentage'],80)
