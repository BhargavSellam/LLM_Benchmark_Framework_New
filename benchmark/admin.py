from django.contrib import admin
from .models import BenchmarkTask, Experiment, ModelResponse, EvaluationResult


@admin.register(BenchmarkTask)
class BenchmarkTaskAdmin(admin.ModelAdmin):
    list_display = ("task_id", "domain", "subdomain", "difficulty", "evaluation_type", "dataset_version")
    list_filter = ("domain", "difficulty", "evaluation_type", "dataset_version")
    search_fields = ("task_id", "prompt", "subdomain")


@admin.register(Experiment)
class ExperimentAdmin(admin.ModelAdmin):
    list_display = ("name", "provider", "model_name", "dataset_version", "status", "created_at")
    list_filter = ("provider", "status", "dataset_version")


@admin.register(ModelResponse)
class ModelResponseAdmin(admin.ModelAdmin):
    list_display = ("experiment", "task", "run_number", "latency_seconds", "total_tokens", "estimated_cost_usd")
    list_filter = ("experiment__provider", "run_number")
    search_fields = ("task__task_id", "experiment__model_name", "raw_response")


@admin.register(EvaluationResult)
class EvaluationResultAdmin(admin.ModelAdmin):
    list_display = (
        "response", "relevance_score", "factuality_score", "functional_correctness_score",
        "reasoning_score", "consistency_score", "overall_score", "ready_for_formal_use",
    )
    list_filter = ("ready_for_formal_use", "evaluation_method_used")
    search_fields = ("response__task__task_id", "response__experiment__model_name", "evaluation_method_used")
