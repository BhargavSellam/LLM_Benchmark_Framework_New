# LLM-first classifier v3.0

The primary classifier calls an OpenAI model for ordinary prompts. If the API fails,
it logs the failure and uses deterministic rules. Greetings and obvious unsupported
requests are rejected without an API call. An uploaded dataset routes to Data Analysis.

## Setup

1. Extract the ZIP and open the directory containing `manage.py`.
2. Create a virtual environment and activate it.
3. Run `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env` and set `OPENAI_API_KEY`.
5. Set `CLASSIFIER_MODE=llm` and `CLASSIFIER_MODEL=gpt-4.1-mini` (or accessible model).
6. Run `python manage.py migrate`.
7. Run `python manage.py test benchmark.tests.test_task_classifier benchmark.tests.test_primary_classifier`.
8. Run `python manage.py runserver`.

Set `CLASSIFIER_MODE=rules` to avoid classifier API charges and use only offline rules.

## Files changed

- `benchmark/utils/task_classifier.py`: LLM-first, validated JSON, logged failures, offline fallback, expanded reasoning patterns.
- `benchmark/tests/test_task_classifier.py`: legacy tests force offline rules.
- `benchmark/tests/test_primary_classifier.py`: mocked primary/fallback tests.
- `.env.example`: classifier settings.

## Research notes

Record the classifier model identifier and classifier version for reproducibility.
Freeze classifications in batch experiments. Temperature 0 is not a guarantee of
identical results. Confidence 0.75 is a display placeholder, not a calibrated
probability. No live provider API calls have been tested here.
Never commit `.env` or API keys.
