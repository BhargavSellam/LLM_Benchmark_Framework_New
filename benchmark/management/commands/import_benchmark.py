import json
from pathlib import Path
import pandas as pd
from django.core.management.base import BaseCommand, CommandError
from benchmark.models import BenchmarkTask
from benchmark.services.dataset_validation import validate_dataframe


def parse_config(value):
    if pd.isna(value) or str(value).strip() == "":
        return {}
    return json.loads(str(value))


class Command(BaseCommand):
    help = "Import reference-free benchmark tasks from Excel."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--dataset-version", default="v1.0")
        parser.add_argument("--sheet", default="Benchmark Dataset")
        parser.add_argument("--allow-warnings", action="store_true")

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")
        df = pd.read_csv(path) if path.suffix.lower() == ".csv" else pd.read_excel(path, sheet_name=options["sheet"])
        validation = validate_dataframe(df)
        if validation["errors"]:
            raise CommandError("Validation errors: " + " | ".join(validation["errors"]))
        if validation["warnings"] and not options["allow_warnings"]:
            raise CommandError("Validation warnings found. Review them or rerun with --allow-warnings.")

        created = updated = 0
        for _, row in df.iterrows():
            _, was_created = BenchmarkTask.objects.update_or_create(
                task_id=str(row["Task_ID"]).strip(),
                defaults={
                    "domain": str(row["Domain"]).strip(),
                    "subdomain": "" if pd.isna(row["Subdomain"]) else str(row["Subdomain"]).strip(),
                    "difficulty": str(row["Difficulty"]).strip(),
                    "prompt": str(row["Prompt"]).strip(),
                    "evaluation_type": str(row["Evaluation_Type"]).strip(),
                    "evaluation_config": parse_config(row["Evaluation_Config"]),
                    "source_type": "" if pd.isna(row["Source_Type"]) else str(row["Source_Type"]).strip(),
                    "dataset_version": options["dataset_version"],
                },
            )
            created += int(was_created)
            updated += int(not was_created)
        self.stdout.write(self.style.SUCCESS(f"Import complete. Created: {created}, Updated: {updated}"))
