# Execution and code modifications (Windows PowerShell)

## 1. Install and run

Install Python 3.11–3.13. Extract this ZIP and open a terminal in the folder containing `manage.py`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python manage.py migrate
python manage.py check
python manage.py test benchmark.tests.test_task_classifier
python manage.py runserver
```

If Python 3.12 is not installed, replace `py -3.12` with `py -3.11` or a supported installed version. If PowerShell blocks activation, run `.venv\Scripts\python.exe` instead of `python` for subsequent commands.

Open http://127.0.0.1:8000/

## 2. Configure `.env`

Set `OPENAI_API_KEY`, `GEMINI_API_KEY`, and `ANTHROPIC_API_KEY` as available. Set `JUDGE_PROVIDER` to a provider with a working key. **Verify the exact model IDs and pricing for your account** before attempting comparisons. Do not commit `.env` or expose API keys.

For ambiguous prompt classification with OpenAI fallback, set:

```env
ENABLE_LLM_CLASSIFIER=1
CLASSIFIER_MODEL=gpt-4.1-mini
```

Fallback requires `OPENAI_API_KEY` and access to the model. With `ENABLE_LLM_CLASSIFIER=0`, uncertain questions may still be Unsupported. This classifier does not guarantee correct classification of every possible prompt.

## 3. Test individual prompts

```powershell
python manage.py shell
```

```python
from benchmark.utils.task_classifier import classify_prompt_detailed
for prompt in ['Write a code for palindrome', 'Explain Kubernetes architecture', 'Find the missing number in a sequence', 'Write an article on cybersecurity', 'Compare sales performance across months']:
    print(prompt, classify_prompt_detailed(prompt))
```

## 4. Benchmark dataset

```powershell
python manage.py validate_benchmark data/benchmark_dataset_reference_free_v1_1.csv
python manage.py import_benchmark data/benchmark_dataset_reference_free_v1_1.csv --version v1.1
```

## 5. What changed compared with original MVP

- `benchmark/utils/task_classifier.py`: classifier v2.1 uses intent-oriented regex patterns for five domains, deterministic scoring, domain precedence, and optional OpenAI JSON fallback on ambiguous prompts. Returns the original `ClassificationResult(domain, confidence, reason, supported)` interface.
- `benchmark/tests/test_task_classifier.py`: expanded cross-domain test prompts for coding, reasoning, factual QA, writing, data and Unsupported.
- `.env.example`: optional classifier settings.
- `.gitignore`: excludes local secrets, virtual environments and SQLite data.
- `EXECUTION_AND_MODIFICATIONS.md`: this guide.

## 6. Important scope and known limitations

This package is the existing Django comparator MVP **with the updated all-domain classifier**. It is not a claim that automated batch experiments, objective code execution, statistical validation, and a full experiment dashboard have been implemented. The current evaluation uses a rubric-based LLM judge; its correctness scores are judge assessments, not independently proven ground truth. Model calls require live API credentials and may fail due to permissions, model availability, rate limits, or credits. Heuristic classifier confidence is not calibrated probability. Dataset uploads route to Data Analysis.

Before submitting experimental findings, run integration tests with real API access, validate provider model IDs and pricing, freeze experiment settings, and record failed calls and ties.
