# Reference-Free LLM Benchmark — Supervisor MVP

This is a fast end-to-end Django prototype for the MRes project. It accepts one prompt, classifies the task, sends the same prompt to configured OpenAI, Gemini and Claude APIs, anonymises successful responses, asks a configurable judge LLM to score them against a fixed rubric, and displays a transparent ranking with latency and estimated cost shown separately.

## Important research scope

This MVP deliberately does **not** use a predefined reference answer. It is also deliberately honest about its limitation: the LLM judge does not independently prove factual correctness. Evidence retrieval for factual QA, sandboxed functional testing for code, computational verification, repeated-run consistency and formal statistical analysis are subsequent evaluation layers.

## Windows quick start

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open http://127.0.0.1:8000/

## API configuration

Edit `.env` and add at least one competing model key. For a multi-model comparison, add all three:

- `OPENAI_API_KEY`
- `GEMINI_API_KEY`
- `ANTHROPIC_API_KEY`

The provider named by `JUDGE_PROVIDER` must also have a valid key. The default judge is OpenAI.

## Current pipeline

```text
User prompt
  -> deterministic task classifier
  -> OpenAI / Gemini / Claude
  -> anonymise successful outputs as A/B/C
  -> blinded LLM-as-a-Judge rubric
  -> quality percentage + individual scores
  -> ranking
  -> latency and cost displayed separately
```

## Rubric

Each response receives 0–5 for correctness, relevance, completeness, coherence, clarity and instruction following. The prototype quality percentage is the unweighted mean normalised to 0–100. Cost and latency are **not** mixed into the quality score because their weights have not yet been academically justified.

## What to tell the supervisor

> The current prototype demonstrates the complete reference-free comparison pipeline. It does not compare responses with stored reference answers. Competing outputs are anonymised before rubric-based evaluation, and latency and cost are captured separately. The next experimental stage strengthens domain validity through evidence retrieval for factual tasks, sandboxed execution for coding tasks, computational verification where possible, repeated-run consistency and judge-agreement analysis.

## Before formal experiments

1. Freeze exact provider/model versions and generation parameters.
2. Verify and record API pricing and replace any zero pricing placeholders in `.env`.
3. Add domain-specific evaluators rather than treating judge correctness as ground truth.
4. Run repeated trials and measure consistency.
5. Consider multiple judges / judge-agreement checks to reduce dependence on one evaluator.
6. Log prompts, model outputs, timestamps, token usage, errors and evaluator configuration for reproducibility.

## Dataset commands retained from the earlier project

```powershell
python manage.py validate_benchmark data/benchmark_dataset_reference_free_v1_1.csv
python manage.py import_benchmark data/benchmark_dataset_reference_free_v1_1.csv --version v1.1
```

## Five-domain scope (updated MVP)

The live comparator now accepts only prompts that can be classified into one of the dissertation's five supported domains: **Coding, Logical Reasoning, Factual QA, Long-Form Writing, and Data Analysis**. Prompts without enough domain evidence are rejected before provider API calls are made.

Classification is implemented in `benchmark/utils/task_classifier.py` using transparent weighted phrase/keyword evidence. The result includes the domain, a classifier confidence value, a short reason, and a supported/unsupported flag. Domain evaluation routing is defined in `benchmark/services/evaluation_router.py`.

The current six rubric scores are still produced by the blinded LLM judge. The router records the intended domain-specific verification method (functional testing, reasoning validation, factual verification, human validation, or data validation); those objective verification mechanisms should be implemented/validated separately before claiming formal ground-truth verification.

## Structured dataset upload for Data Analysis
The Live Compare page accepts optional `.csv`, `.tsv`, `.xlsx`, `.xls`, and `.json` datasets (10 MB MVP limit). When a supported dataset is uploaded, the task is routed to Data Analysis. Django/pandas parses the file once and builds one provider-neutral dataset representation; the same representation and user question are sent to all configured LLMs and to the blinded judge. The UI shows dataset metadata and a small preview. Large datasets are truncated in the model context, and the system explicitly warns models not to claim calculations over unseen rows. This is an MVP grounding mechanism; deterministic computation/verification for arbitrary analytical questions is a separate next-stage component.
