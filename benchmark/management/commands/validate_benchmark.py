import json
from pathlib import Path
import pandas as pd
from django.core.management.base import BaseCommand, CommandError
from benchmark.services.dataset_validation import validate_dataframe


class Command(BaseCommand):
    help = "Validate the reference-free benchmark Excel dataset."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--json-output", default=None)
        parser.add_argument("--sheet", default="Benchmark Dataset")

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            raise CommandError(f"File not found: {path}")
        df = pd.read_csv(path) if path.suffix.lower() == ".csv" else pd.read_excel(path, sheet_name=options["sheet"])
        result = validate_dataframe(df)
        self.stdout.write(f"Rows: {result['rows']}")
        for e in result["errors"]:
            self.stdout.write(self.style.ERROR(f"ERROR: {e}"))
        for w in result["warnings"]:
            self.stdout.write(self.style.WARNING(f"WARNING: {w}"))
        if options["json_output"]:
            out = Path(options["json_output"])
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        if result["errors"]:
            raise CommandError("Dataset validation failed.")
        self.stdout.write(self.style.SUCCESS("Dataset validation passed."))
