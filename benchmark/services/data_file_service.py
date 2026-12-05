"""Safe, provider-neutral parsing for structured data-analysis uploads.

The application parses the uploaded file once and converts it to the same textual
representation for every LLM provider. Files are processed in memory and are not
persisted by this service.
"""
from __future__ import annotations

import io
import json
from dataclasses import dataclass, asdict
from pathlib import Path

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".xlsx", ".xls", ".json"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_CONTEXT_CHARS = 60_000
MAX_PREVIEW_ROWS = 10
MAX_CONTEXT_ROWS = 250


class DatasetUploadError(ValueError):
    pass


@dataclass
class DatasetContext:
    filename: str
    extension: str
    rows: int
    columns: int
    column_names: list[str]
    dtypes: dict[str, str]
    missing_values: dict[str, int]
    preview_records: list[dict]
    model_context: str
    context_truncated: bool

    def to_dict(self):
        return asdict(self)


def _json_safe(value):
    if pd.isna(value):
        return None
    if hasattr(value, "isoformat"):
        try:
            return value.isoformat()
        except Exception:
            pass
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass
    return value


def _records(df: pd.DataFrame, limit: int) -> list[dict]:
    records = []
    for row in df.head(limit).to_dict(orient="records"):
        records.append({str(k): _json_safe(v) for k, v in row.items()})
    return records


def _read_dataframe(uploaded_file, extension: str) -> pd.DataFrame:
    uploaded_file.seek(0)
    raw = uploaded_file.read()
    if not raw:
        raise DatasetUploadError("The uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise DatasetUploadError("The uploaded dataset is larger than the 10 MB MVP limit.")

    stream = io.BytesIO(raw)
    try:
        if extension == ".csv":
            return pd.read_csv(stream)
        if extension == ".tsv":
            return pd.read_csv(stream, sep="\t")
        if extension in {".xlsx", ".xls"}:
            return pd.read_excel(stream)
        if extension == ".json":
            try:
                return pd.read_json(stream)
            except ValueError:
                stream.seek(0)
                obj = json.loads(stream.read().decode("utf-8-sig"))
                if isinstance(obj, dict):
                    # Common API-style JSON: {"data": [...]}.
                    list_values = [v for v in obj.values() if isinstance(v, list)]
                    if len(list_values) == 1:
                        obj = list_values[0]
                return pd.DataFrame(obj)
    except Exception as exc:
        raise DatasetUploadError(f"Could not parse {extension} dataset: {exc}") from exc

    raise DatasetUploadError(f"Unsupported dataset type: {extension}")


def parse_uploaded_dataset(uploaded_file) -> DatasetContext:
    filename = Path(getattr(uploaded_file, "name", "dataset")).name
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise DatasetUploadError(f"Unsupported file type '{extension or 'unknown'}'. Supported types: {supported}.")

    declared_size = getattr(uploaded_file, "size", None)
    if declared_size is not None and declared_size > MAX_UPLOAD_BYTES:
        raise DatasetUploadError("The uploaded dataset is larger than the 10 MB MVP limit.")

    df = _read_dataframe(uploaded_file, extension)
    if df.empty:
        raise DatasetUploadError("The dataset contains no rows.")
    if len(df.columns) == 0:
        raise DatasetUploadError("The dataset contains no columns.")

    # Normalise column labels so every provider receives identical names.
    df.columns = [str(c).strip() or f"column_{i+1}" for i, c in enumerate(df.columns)]
    dtypes = {str(c): str(df[c].dtype) for c in df.columns}
    missing = {str(c): int(df[c].isna().sum()) for c in df.columns}
    preview = _records(df, MAX_PREVIEW_ROWS)

    schema_text = "\n".join(
        f"- {c}: dtype={dtypes[c]}, missing={missing[c]}" for c in df.columns
    )
    rows_for_context = _records(df, MAX_CONTEXT_ROWS)
    row_text = json.dumps(rows_for_context, ensure_ascii=False, default=str)
    truncated = len(df) > MAX_CONTEXT_ROWS

    model_context = (
        "DATASET METADATA\n"
        f"Filename: {filename}\n"
        f"Rows: {len(df)}\n"
        f"Columns: {len(df.columns)}\n"
        f"Schema:\n{schema_text}\n\n"
        "DATASET ROWS (JSON RECORDS)\n"
        f"{row_text}"
    )
    if len(model_context) > MAX_CONTEXT_CHARS:
        model_context = model_context[:MAX_CONTEXT_CHARS]
        truncated = True
    if truncated:
        model_context += (
            "\n\nNOTE: The dataset representation was truncated for the MVP model context. "
            "Do not claim calculations over unseen rows unless the required value can be established from the supplied context."
        )

    return DatasetContext(
        filename=filename,
        extension=extension,
        rows=int(len(df)),
        columns=int(len(df.columns)),
        column_names=[str(c) for c in df.columns],
        dtypes=dtypes,
        missing_values=missing,
        preview_records=preview,
        model_context=model_context,
        context_truncated=truncated,
    )


def build_data_analysis_prompt(question: str, dataset: DatasetContext) -> str:
    """Build one identical, grounded prompt for all providers and for the judge."""
    return f"""You are analysing a user-provided structured dataset.
Use only the dataset information supplied below for dataset-specific claims.
Show the calculation or reasoning used for numerical conclusions when practical.
If the supplied dataset context is insufficient, state that limitation rather than inventing values.

USER QUESTION
{question}

{dataset.model_context}
""".strip()
