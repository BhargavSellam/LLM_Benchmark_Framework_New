from django.db import models


class BenchmarkTask(models.Model):
    task_id = models.CharField(max_length=30, unique=True)
    domain = models.CharField(max_length=100)
    subdomain = models.CharField(max_length=100, blank=True)
    difficulty = models.CharField(max_length=20)
    prompt = models.TextField()
    evaluation_type = models.CharField(max_length=100, default="auto")
    evaluation_config = models.JSONField(default=dict, blank=True)
    source_type = models.CharField(max_length=255, blank=True)
    dataset_version = models.CharField(max_length=30, default="v1.0")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["task_id"]

    def __str__(self):
        return f"{self.task_id} - {self.domain}"


class Experiment(models.Model):
    name = models.CharField(max_length=150)
    provider = models.CharField(max_length=50)
    model_name = models.CharField(max_length=120)
    dataset_version = models.CharField(max_length=30, default="v1.0")
    temperature = models.FloatField(default=0.0)
    max_tokens = models.PositiveIntegerField(default=1000)
    status = models.CharField(max_length=30, default="planned")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.model_name})"


class ModelResponse(models.Model):
    experiment = models.ForeignKey(Experiment, on_delete=models.CASCADE, related_name="responses")
    task = models.ForeignKey(BenchmarkTask, on_delete=models.CASCADE, related_name="responses")
    run_number = models.PositiveIntegerField(default=1)
    raw_response = models.TextField(blank=True)
    latency_seconds = models.FloatField(null=True, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    total_tokens = models.PositiveIntegerField(null=True, blank=True)
    estimated_cost_usd = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["experiment", "task", "run_number"],
                name="unique_experiment_task_run",
            )
        ]

    def __str__(self):
        return f"{self.experiment} - {self.task.task_id} - Run {self.run_number}"


class EvaluationResult(models.Model):
    response = models.OneToOneField(ModelResponse, on_delete=models.CASCADE, related_name="evaluation")
    evaluation_method_used = models.CharField(max_length=100, blank=True)
    relevance_score = models.FloatField(null=True, blank=True)
    completeness_score = models.FloatField(null=True, blank=True)
    coherence_score = models.FloatField(null=True, blank=True)
    clarity_score = models.FloatField(null=True, blank=True)
    instruction_following_score = models.FloatField(null=True, blank=True)
    factuality_score = models.FloatField(null=True, blank=True)
    hallucination_score = models.FloatField(null=True, blank=True)
    functional_correctness_score = models.FloatField(null=True, blank=True)
    reasoning_score = models.FloatField(null=True, blank=True)
    semantic_relevance_score = models.FloatField(null=True, blank=True)
    consistency_score = models.FloatField(null=True, blank=True)
    overall_score = models.FloatField(null=True, blank=True)
    evaluation_details = models.JSONField(default=dict, blank=True)
    ready_for_formal_use = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    evaluated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Evaluation: {self.response}"


class ResearchRun(models.Model):
    name = models.CharField(max_length=150)
    mode = models.CharField(max_length=20)
    status = models.CharField(max_length=20, default='queued')
    configuration = models.JSONField(default=dict)
    tasks = models.JSONField(default=list)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)


class ResearchObservation(models.Model):
    run = models.ForeignKey(ResearchRun, on_delete=models.CASCADE, related_name='observations')
    task_id = models.CharField(max_length=100)
    domain = models.CharField(max_length=100)
    repetition = models.PositiveIntegerField()
    provider = models.CharField(max_length=60)
    model = models.CharField(max_length=150)
    response = models.JSONField(default=dict)
    objective = models.JSONField(default=dict)
    assessments = models.JSONField(default=list)
    quality = models.FloatField(null=True)
