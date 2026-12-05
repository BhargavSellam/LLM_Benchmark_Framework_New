from django.test import TestCase
from unittest.mock import patch
from benchmark.services.research import create_run, execute
from benchmark.prompts.judge_prompt import RUBRIC

class ResearchWorkflowTests(TestCase):
    @patch('benchmark.services.research.evaluate_anonymous')
    @patch('benchmark.services.research.generate_all')
    def test_persistence(self, generate, judge):
        generate.return_value=[{'provider':p,'model':p,'text':'4','error':''} for p in ['OpenAI','Google Gemini','Anthropic Claude']]
        judge.side_effect=lambda prompt,answers,provider:{'scores':{k:{**dict.fromkeys(RUBRIC,4),'quality_percentage':80} for k in answers},'judge':provider}
        run=create_run('test','batch',[{'id':'1','domain':'Logical Reasoning','prompt':'2+2','config':{'verification':'numeric','expected':4}}],['openai','gemini'],2,2,True)
        execute(run);run.refresh_from_db()
        self.assertEqual(run.status,'completed');self.assertEqual(run.observations.count(),6)
        o=run.observations.first();self.assertEqual(o.quality,80);self.assertEqual(len(o.assessments),8);self.assertEqual(o.objective['score'],100)
        self.assertEqual(self.client.get(f'/research/{run.pk}/').status_code,200)
        self.assertEqual(self.client.get(f'/research/{run.pk}/export/json/').status_code,200)
