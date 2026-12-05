from django.db.models import Avg, Count, Sum
from django.shortcuts import render

from .models import BenchmarkTask, Experiment, ModelResponse
from .services.data_file_service import (
    DatasetUploadError,
    build_data_analysis_prompt,
    parse_uploaded_dataset,
)
from .services.judge_evaluator import evaluate_anonymous
from .services.model_clients import generate_all
from .services.ranking import rank_results
from .services.evaluation_router import get_evaluation_strategy
from .utils.task_classifier import DOMAIN_LABELS, classify_prompt_detailed


EVALUATION_PARAMETER_LABELS = [
    ("correctness", "Correctness"),
    ("relevance", "Relevance"),
    ("completeness", "Completeness"),
    ("coherence", "Coherence"),
    ("clarity", "Clarity"),
    ("instruction_following", "Instruction Following"),
]


def evaluation_details(request):
    """Display the most recent interactive comparison's real judge feedback."""
    reports = request.session.get("evaluation_details_reports", [])
    try:
        selected = int(request.GET.get("model", 0))
    except (TypeError, ValueError):
        selected = 0
    if reports:
        selected = max(0, min(selected, len(reports) - 1))
        active_report = reports[selected]
    else:
        active_report = None
    return render(request, "benchmark/evaluation_details.html", {
        "reports": reports,
        "active_report": active_report,
        "selected_model": selected,
    })


def dashboard(request):
    context = {
        "task_count": BenchmarkTask.objects.count(),
        "experiment_count": Experiment.objects.count(),
        "response_count": ModelResponse.objects.count(),
        "average_latency": ModelResponse.objects.aggregate(v=Avg("latency_seconds"))["v"],
        "total_cost": ModelResponse.objects.aggregate(v=Sum("estimated_cost_usd"))["v"],
        "domain_breakdown": BenchmarkTask.objects.values("domain").annotate(total=Count("id")).order_by("domain"),
        "recent_experiments": Experiment.objects.order_by("-created_at")[:5],
    }
    return render(request, "benchmark/dashboard.html", context)


def live_compare(request):
    context = {}
    if request.method == "POST":
        prompt = (request.POST.get("prompt") or "").strip()
        uploaded_file = request.FILES.get("dataset_file")
        context["prompt"] = prompt

        if not prompt:
            context["page_error"] = "Enter a question or prompt before running the comparison."
            return render(request, "benchmark/live_compare.html", context)

        dataset = None
        if uploaded_file:
            try:
                dataset = parse_uploaded_dataset(uploaded_file)
                context["dataset"] = dataset
            except DatasetUploadError as exc:
                context["page_error"] = str(exc)
                return render(request, "benchmark/live_compare.html", context)

        classification = classify_prompt_detailed(prompt, has_dataset=dataset is not None)
        task_type = classification.domain
        context.update({
            "task_type": task_type,
            "domain_label": DOMAIN_LABELS.get(task_type, task_type.title()),
            "classification": classification,
        })

        if not classification.supported:
            context["page_error"] = classification.reason
            return render(request, "benchmark/live_compare.html", context)

        # The structured dataset is parsed once by our application and the exact same
        # representation is sent to every provider. This avoids provider-specific file parsing.
        model_prompt = build_data_analysis_prompt(prompt, dataset) if dataset else prompt
        evaluation_strategy = get_evaluation_strategy(task_type)
        from .services.research import create_run, execute
        import os
        judges = list(dict.fromkeys(j.strip().lower() for j in os.getenv('PLAYGROUND_JUDGES', 'local').split(',') if j.strip().lower() in ('openai','gemini','anthropic','local')))
        selected = request.POST.get('judge_provider', 'configured')
        if selected == 'local': judges = ['local']
        if not judges:
            context['page_error'] = 'Configure valid PLAYGROUND_JUDGES in the environment.'
            return render(request, 'benchmark/live_compare.html', context)
        run = create_run('Interactive comparison','interactive',[{'id':'interactive','domain':DOMAIN_LABELS.get(task_type,task_type),'prompt':model_prompt,'config':{}}],judges)
        execute(run)
        provider_results=[]; scores={}; label_map={}; failed=[]
        from statistics import mean
        from .prompts.judge_prompt import RUBRIC
        for i,o in enumerate(run.observations.all()):
            provider_results.append(o.response)
            if o.response.get('error') or not o.response.get('text'): failed.append(o.response); continue
            label=next((a["label"] for a in o.assessments if a["order"]=="original"), chr(65+i));label_map[label]=i
            valid=[a['scores'] for a in o.assessments if a.get('scores') and a['order']=='original']
            provider_results[-1] = {**o.response, "feedback": o.assessments, "assessment_count": len(valid)}
            if o.quality is not None and valid:
                scores[label]={k:mean(a[k] for a in valid) for k in RUBRIC};scores[label]['quality_percentage']=o.quality
                scores[label]["reason"] = " ".join(a.get("reason", "") for a in valid if a.get("reason"))
        ranked_success=rank_results(provider_results,scores,label_map)

        # Preserve the most recent interactive comparison in the user's session so
        # the Evaluation Details tab can show the exact feedback from this run.
        reports = []
        for result in ranked_success:
            if result.get("quality_percentage") is None or result.get("error"):
                continue
            score_row = result.get("scores") or {}
            assessments = result.get("feedback") or []
            valid_assessments = [a.get("scores") for a in assessments
                                 if isinstance(a, dict) and a.get("order") == "original"
                                 and isinstance(a.get("scores"), dict) and a.get("scores")]
            parameters = []
            for key, label_text in EVALUATION_PARAMETER_LABELS:
                explanations = []
                for assessment in valid_assessments:
                    explanation = (assessment.get("criterion_reasons") or {}).get(key, "")
                    if isinstance(explanation, str) and explanation.strip() and explanation.strip() not in explanations:
                        explanations.append(explanation.strip())
                parameters.append({
                    "key": key,
                    "label": label_text,
                    "score": score_row.get(key),
                    "percent": round(float(score_row.get(key)) * 20, 1) if score_row.get(key) is not None else 0,
                    "explanation": " ".join(explanations) or "No parameter-specific explanation was returned by the judge for this criterion.",
                })
            overall_feedback = []
            for assessment in valid_assessments:
                reason = assessment.get("reason", "")
                if isinstance(reason, str) and reason.strip() and reason.strip() not in overall_feedback:
                    overall_feedback.append(reason.strip())
            reports.append({
                "provider": result.get("provider", "Model"),
                "model": result.get("model", ""),
                "anonymous_label": result.get("anonymous_label", ""),
                "quality_percentage": result.get("quality_percentage"),
                "overall_feedback": " ".join(overall_feedback) or "No overall evaluation feedback was returned for this model.",
                "parameters": parameters,
            })
        request.session["evaluation_details_reports"] = reports
        request.session["evaluation_details_prompt"] = prompt
        request.session.modified = True

        judge={'ok':bool(scores),'error':run.error or 'No complete judge assessments'}
        context['research_run']=run

        context.update({
            "evaluation_strategy": evaluation_strategy,
            "ranked_results": ranked_success,
            "failed_results": failed,
            "winner": next((r for r in ranked_success if r.get("quality_percentage") is not None), None),
            "judge": judge,
        })

    return render(request, "benchmark/live_compare.html", context)


def methodology(request):
    """Explain the academic basis of the existing rubric."""
    return render(request, "benchmark/methodology.html")
