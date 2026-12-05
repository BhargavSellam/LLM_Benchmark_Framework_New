import json
import os
import time
from django.shortcuts import render
from django.http import HttpResponse, HttpResponseNotFound
from django.views.decorators.http import require_http_methods
from .services.judge_evaluator import evaluate_anonymous
from .prompts.judge_prompt import RUBRIC

DOMAINS = ['Coding', 'Logical Reasoning', 'Factual Question Answering', 'Long-Form Writing', 'Data Analysis']

@require_http_methods(['GET', 'POST'])
def local_evaluation(request):
    context = {'domains': DOMAINS, 'model': os.getenv('LOCAL_JUDGE_MODEL', 'qwen2.5:3b')}
    if request.method == 'POST':
        request.session.pop('local_result', None)
        domain = request.POST.get('domain', '')
        prompt = request.POST.get('prompt', '').strip()
        answer = request.POST.get('answer', '').strip()
        context.update(domain=domain, prompt=prompt, answer=answer)
        if domain not in DOMAINS or not prompt or not answer or len(prompt)+len(answer)>11000:
            context['error'] = 'Select a domain and enter a prompt and response (combined maximum 11,000 characters).'
        else:
            start = time.perf_counter()
            result = evaluate_anonymous(f'Domain: {domain}\nTask: {prompt}', {'A': answer}, 'local')
            if result['ok']:
                scores = result['scores']['A']
                record = {'domain': domain, 'prompt': prompt, 'candidate_response': answer, 'judge': result['judge'], 'scores': scores, 'total_score': sum(scores[k] for k in RUBRIC), 'percentage': scores['quality_percentage'], 'latency_seconds': round(time.perf_counter()-start, 2), 'label_status': 'unverified_model_prediction', 'judge_prompt': result['prompt'], 'raw': result['raw']}
                request.session['local_result'] = record
                context['result'] = record
                context['criteria'] = [{'label': k.replace('_',' ').title(), 'score': scores[k], 'reason': scores['criterion_reasons'].get(k,'')} for k in RUBRIC]
            else:
                context['error'] = result.get('error', 'Evaluation failed')
    return render(request, 'benchmark/local.html', context)

def local_export(request):
    record = request.session.get('local_result')
    if not record: return HttpResponseNotFound('No successful local evaluation in this session.')
    response = HttpResponse(json.dumps(record, indent=2), content_type='application/json')
    response['Content-Disposition'] = 'attachment; filename="local_evaluation.json"'
    return response
