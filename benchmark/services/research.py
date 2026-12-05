import hashlib, json, os, random, platform
from statistics import mean
from django.utils.timezone import now
from benchmark.models import ResearchRun, ResearchObservation
from .model_clients import generate_all
from .judge_evaluator import evaluate_anonymous
from .research_metrics import verify
from benchmark.prompts.judge_prompt import RUBRIC


def create_run(name, mode, tasks, judges, repetitions=1, repeats=1, bias=False, seed=42):
    config={'judges':judges,'generation_repetitions':repetitions,'judge_repetitions':repeats,'order_test':bias,'seed':seed,'rubric':RUBRIC,'version':'5.0','judge_prompt_version':'5.0','python':platform.python_version(),'dataset_sha256':hashlib.sha256(json.dumps(tasks,sort_keys=True).encode()).hexdigest(), 'provider_configuration':{k:v for k,v in os.environ.items() if k.endswith(('_MODEL','_MAX_TOKENS','_USD_PER_MTOK'))}, 'generation_settings':'Provider defaults except configured Anthropic max tokens'}
    return ResearchRun.objects.create(name=name,mode=mode,tasks=tasks,configuration=config)


def execute(run):
    if not ResearchRun.objects.filter(pk=run.pk,status='queued').update(status='running'): return
    run.status='running'; c=run.configuration; rng=random.Random(c['seed'])
    try:
        for task in run.tasks:
            for rep in range(1,c['generation_repetitions']+1):
                results=generate_all(task['prompt']); observations=[]
                for r in results:
                    valid=bool(r.get('text') and not r.get('error'))
                    observations.append(ResearchObservation.objects.create(run=run,task_id=task['id'],domain=task['domain'],repetition=rep,provider=r['provider'],model=r['model'],response=r,objective=verify(r['text'],task.get('config',{})) if valid else {'score':None,'method':'unavailable'}))
                indices=[i for i,r in enumerate(results) if r.get('text') and not r.get('error')]; rng.shuffle(indices)
                for judge in c['judges']:
                    for repeat in range(c['judge_repetitions']):
                        for order, ids in [('original',indices)]+([('reversed',indices[::-1])] if c['order_test'] and len(indices)>1 else []):
                            if not ids: continue
                            labels={chr(65+j):i for j,i in enumerate(ids)}
                            evaluation=evaluate_anonymous(task['prompt'],{label:results[i]['text'] for label,i in labels.items()},judge)
                            for label,i in labels.items():
                                o=observations[i]; o.assessments.append({'judge':judge,'identity':evaluation.get('judge'),'repeat':repeat+1,'order':order,'position':ids.index(i)+1,'label':label,'label_map':{k:results[v]['provider'] for k,v in labels.items()},'scores':evaluation.get('scores',{}).get(label),'error':evaluation.get('error'),'prompt':evaluation.get('prompt'),'raw':evaluation.get('raw')}); o.save(update_fields=['assessments'])
                for o in observations:
                    valid=[a['scores']['quality_percentage'] for a in o.assessments if a['scores'] and a['order']=='original']
                    expected=len(c['judges'])*c['judge_repetitions']
                    o.quality=mean(valid) if len(valid)==expected and expected else None; o.save(update_fields=['quality'])
        run.status='completed'
    except Exception as exc:
        run.status='failed'; run.error=str(exc)
    finally:
        run.completed_at=now(); run.save(update_fields=['status','error','completed_at'])
    return run
