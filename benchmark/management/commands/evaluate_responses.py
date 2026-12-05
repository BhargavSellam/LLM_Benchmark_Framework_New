from django.core.management.base import BaseCommand
from benchmark.models import ModelResponse, EvaluationResult
from benchmark.services.evaluation import evaluate_response


class Command(BaseCommand):
    help = "Route stored model responses through the reference-free evaluation scaffold."

    def handle(self, *args, **options):
        count = 0
        for response in ModelResponse.objects.select_related("task", "experiment").all():
            result = evaluate_response(response.task, response.raw_response)
            EvaluationResult.objects.update_or_create(
                response=response,
                defaults=result,
            )
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Evaluated/routed {count} response(s)."))
