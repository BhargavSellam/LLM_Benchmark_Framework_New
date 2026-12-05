import json
import pandas as pd

REQUIRED_COLUMNS = {
    "Task_ID", "Domain", "Subdomain", "Difficulty", "Prompt",
    "Evaluation_Type", "Evaluation_Config", "Source_Type", "Dataset_Version",
}
EXPECTED_DOMAINS = {"Coding", "Logical Reasoning", "Factual QA", "Long-Form Writing", "Data Analysis"}
EXPECTED_DIFFICULTIES = {"Easy", "Medium", "Hard"}


def _valid_json(value):
    if pd.isna(value) or str(value).strip() == "":
        return True
    try:
        json.loads(str(value))
        return True
    except (json.JSONDecodeError, TypeError):
        return False


def validate_dataframe(df):
    errors, warnings = [], []
    missing = sorted(REQUIRED_COLUMNS - set(df.columns))
    if missing:
        errors.append(f"Missing required columns: {', '.join(missing)}")
        return {"rows": len(df), "errors": errors, "warnings": warnings}

    if df["Task_ID"].duplicated().any():
        errors.append("Duplicate Task_ID values found.")

    for col in ["Task_ID", "Domain", "Difficulty", "Prompt", "Evaluation_Type", "Dataset_Version"]:
        if df[col].isna().any() or (df[col].astype(str).str.strip() == "").any():
            errors.append(f"Blank values found in required field: {col}")

    domains = set(df["Domain"].dropna().astype(str).str.strip())
    unexpected = domains - EXPECTED_DOMAINS
    missing_domains = EXPECTED_DOMAINS - domains
    if unexpected:
        warnings.append(f"Unexpected domains: {sorted(unexpected)}")
    if missing_domains:
        warnings.append(f"Missing expected domains: {sorted(missing_domains)}")

    difficulties = set(df["Difficulty"].dropna().astype(str).str.strip())
    bad_difficulties = difficulties - EXPECTED_DIFFICULTIES
    if bad_difficulties:
        warnings.append(f"Unexpected difficulty values: {sorted(bad_difficulties)}")

    bad_json_rows = [str(i + 2) for i, v in enumerate(df["Evaluation_Config"].tolist()) if not _valid_json(v)]
    if bad_json_rows:
        errors.append("Invalid JSON in Evaluation_Config at Excel row(s): " + ", ".join(bad_json_rows))

    if len(df) != 100:
        warnings.append(f"Dataset contains {len(df)} tasks; controlled v1 benchmark target is 100.")

    return {"rows": len(df), "errors": errors, "warnings": warnings}
