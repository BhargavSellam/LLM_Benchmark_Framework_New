import csv, io, json
from statistics import mean, stdev
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods
from .models import ResearchRun, ResearchObservation, BenchmarkTask
from .services.research import create_run
from .services.research_metrics import paired_statistics
from .prompts.judge_prompt import RUBRIC


def experiments(request):
    error=''
    if request.method=='POST':
        try:
            judges=list(dict.fromkeys(request.POST.getlist('judges')))
            if not judges or not set(judges)<= {'openai','gemini','anthropic','local'}: raise ValueError('Select valid judges')
            reps=int(request.POST.get('reps',1)); repeats=int(request.POST.get('repeats',1))
            if not 1<=reps<=5 or not 1<=repeats<=5: raise ValueError('Repetitions must be 1–5')
            upload=request.FILES.get('dataset')
            if upload:
                if upload.size>10*1024*1024: raise ValueError('Maximum file size 10 MB')
                if upload.name.lower().endswith('.xlsx'):
                    import openpyxl
                    sheet=openpyxl.load_workbook(upload,read_only=True,data_only=True).active
                    iterator=sheet.values; headers=next(iterator); data=[dict(zip(headers,r)) for r in iterator]
                else: data=list(csv.DictReader(io.StringIO(upload.read().decode('utf-8-sig'))))
                tasks=[{'id':str(r['Task_ID']), 'domain':str(r['Domain']), 'prompt':str(r['Prompt']), 'config':json.loads(r.get('Evaluation_Config') or '{}')} for r in data]
            else:
                tasks=[{'id':t.task_id,'domain':t.domain,'prompt':t.prompt,'config':t.evaluation_config} for t in BenchmarkTask.objects.all()]
            if not tasks or len(tasks)>500 or len({t['id'] for t in tasks})!=len(tasks): raise ValueError('Use 1–500 tasks with unique IDs')
            if any(not t['prompt'].strip() or len(t['id'])>100 or len(t['domain'])>100 or not isinstance(t['config'],dict) for t in tasks): raise ValueError('Invalid task')
            run=create_run((request.POST.get('name') or 'Benchmark')[:150],'batch',tasks,judges,reps,repeats,request.POST.get('bias')=='on')
            return redirect('benchmark:research',pk=run.pk)
        except Exception as exc: error=str(exc)
    return render(request,'benchmark/experiments.html',{'runs':ResearchRun.objects.order_by('-id'),'error':error})


def research(request,pk=None):
    runs=ResearchRun.objects.order_by('-id'); run=get_object_or_404(ResearchRun,pk=pk) if pk else None
    qs=ResearchObservation.objects.filter(run=run) if run else ResearchObservation.objects.filter(run__mode=request.GET.get('mode','interactive'),run__status='completed')
    domain=request.GET.get('domain',''); model=request.GET.get('model',''); domains=sorted(set(qs.values_list('domain',flat=True))); providers=sorted(set(qs.values_list('provider',flat=True)))
    if domain: qs=qs.filter(domain=domain)
    if model: qs=qs.filter(provider=model)
    obs=list(qs); rows=[]; groups={}; judge_pairs={}; bias=[]; consistency=[]
    for o in obs:
        scores=[a for a in o.assessments if a.get('scores')]; original=[a for a in scores if a['order']=='original']; label=o.provider+' / '+o.model
        g=groups.setdefault(label,{'quality':[],'latency':[],'cost':[],'objective':[],'criteria':{k:[] for k in RUBRIC},'n':0,'errors':0}); g['n']+=1; g['errors']+=bool(o.response.get('error') or not o.response.get('text'))
        for key,val in [('quality',o.quality),('latency',o.response.get('latency_seconds')),('cost',o.response.get('estimated_cost_usd')),('objective',o.objective.get('score'))]:
            if val is not None: g[key].append(val)
        for a in original:
            for k in RUBRIC: g['criteria'][k].append(a['scores'][k]*20)
        by={}
        for a in original: by.setdefault(a['identity'],[]).append(a['scores']['quality_percentage'])
        for j,v in by.items():
            judge_pairs.setdefault(j,{})[o.pk]=mean(v)
            if len(v)>1: consistency.append(stdev(v))
        for a in original:
            b=next((b for b in scores if b['identity']==a['identity'] and b['repeat']==a['repeat'] and b['order']=='reversed'),None)
            if b: bias.append({'model':label,'judge':a['identity'],'original_position':a['position'],'reversed_position':b['position'],'delta':b['scores']['quality_percentage']-a['scores']['quality_percentage']})
        rows.append({'task':o.task_id,'model':label,'quality':o.quality})
    summary=[]
    for label,g in groups.items():
        summary.append({'model':label,'n':g['n'],'errors':g['errors'],'scored':len(g['quality']),'quality':mean(g['quality']) if g['quality'] else None,'latency':mean(g['latency']) if g['latency'] else None,'cost':sum(g['cost']) if g['cost'] else None,'objective':mean(g['objective']) if g['objective'] else None,'criteria':[mean(v) if v else None for v in g['criteria'].values()]})
    from scipy.stats import spearmanr
    from itertools import combinations
    import math
    agreement=[]
    for a,b in combinations(judge_pairs,2):
        ids=sorted(judge_pairs[a].keys() & judge_pairs[b].keys()); x=[judge_pairs[a][i] for i in ids]; y=[judge_pairs[b][i] for i in ids]; rho=float(spearmanr(x,y).statistic) if len(ids)>1 and len(set(x))>1 and len(set(y))>1 else None
        agreement.append({'a':a,'b':b,'n':len(ids),'rho':rho if rho is not None and math.isfinite(rho) else None,'mae':mean(abs(i-j) for i,j in zip(x,y)) if ids else None})
    stats=paired_statistics(rows) if run and run.mode=='batch' and run.status=='completed' else None
    chart=[]
    for d in sorted({o.domain for o in obs}):
        chart.append({'domain':d,'values':[mean(v) if (v:=[o.quality for o in obs if o.domain==d and o.provider+' / '+o.model==g['model'] and o.quality is not None]) else None for g in summary]})
    return render(request,'benchmark/research.html',{'run':run,'runs':runs,'summary':summary,'count':len(obs),'observations':obs[:100],'domains':domains,'providers':providers,'domain':domain,'model':model,'stats':stats,'agreement':agreement,'bias':bias[:100],'bias_count':len(bias),'consistency':mean(consistency) if consistency else None,'chart':chart,'criteria':RUBRIC,'prompt_count':len({(o.run_id,o.task_id) for o in obs}),'average_quality':mean(v) if (v:=[o.quality for o in obs if o.quality is not None]) else None,'completed_count':len({o.run_id for o in obs if o.run.status=='completed'}),'recent_runs':runs[:5]})


def export(request,pk,fmt):
    run=get_object_or_404(ResearchRun,pk=pk); observations=list(run.observations.values()); payload={'id':run.pk,'name':run.name,'mode':run.mode,'status':run.status,'configuration':run.configuration,'tasks':run.tasks,'observations':observations}
    if fmt=='json': response=HttpResponse(json.dumps(payload,indent=2,default=str),content_type='application/json')
    else:
        columns=['task_id','domain','repetition','provider','model','quality','response','objective','assessments']; data=[[json.dumps(o[k],ensure_ascii=False) if isinstance(o[k],(dict,list)) else o[k] for k in columns] for o in observations]
        def safe(v): return "'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v
        if fmt=='csv':
            response=HttpResponse(content_type='text/csv'); writer=csv.writer(response); writer.writerow(columns);writer.writerows([[safe(v) for v in row] for row in data])
        elif fmt=='xlsx':
            from openpyxl import Workbook
            wb=Workbook(); ws=wb.active;ws.title='Observations';ws.append(columns)
            for row in data: ws.append([safe(v) for v in row])
            meta=wb.create_sheet('Configuration');meta.append(['Field','Value']);
            for k,v in run.configuration.items():meta.append([k,safe(json.dumps(v))])
            buffer=io.BytesIO();wb.save(buffer);response=HttpResponse(buffer.getvalue(),content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        else: return HttpResponse(status=404)
    response['Content-Disposition']=f'attachment; filename="research-{pk}.{fmt}"';return response


def history(request):
    return render(request,"benchmark/history.html",{"runs":ResearchRun.objects.order_by("-id")})
