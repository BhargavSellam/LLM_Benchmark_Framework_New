# LLM Research Lab v4

Upgrade of the supplied V3 Django project. Local research use only; no authentication or tenant isolation for these pages. Do not expose to the public internet. Prompts and uploaded data are stored and sent to selected external API providers; use non-sensitive research data.

## Windows PowerShell setup

Extract ZIP, open its project folder in VS Code terminal:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`: set API keys and model IDs available to your accounts. Existing model identifiers were retained, not independently verified. Set actual per-million token pricing; if omitted cost is unknown. Never commit `.env`. Then:

```powershell
python manage.py migrate
python manage.py check
python manage.py test
python manage.py runserver
```

Open http://127.0.0.1:8000/ for custom prompts or `/dashboard/` for analytics. Use `/experiments/` to upload the supplied `data/benchmark_dataset_reference_free_v1_1.csv` or a validated custom CSV/XLSX. For a pilot use a few tasks first. Select judges, repeat counts and optional order reversal. Queue, then in a second activated terminal run `python manage.py run_research`. Refresh the experiment page. This management command drains queued jobs and exits; it is not a permanent worker. Interrupted running jobs are retained; create a new run rather than silently mixing partial runs. Interactive comparisons execute synchronously.

## Independent checking

Optional Evaluation_Config JSON in each benchmark row supports:

* `{"verification":"exact","expected":"Paris"}` (case-insensitive stripped whole response).
* `{"verification":"numeric","expected":42,"tolerance":0.01}` (whole response must be numeric).
* `{"verification":"word_count","minimum":100,"maximum":150}` (constraint compliance, not accuracy).

Design prompts to produce the requested output format; independently validate references. Existing dataset config entries without references remain unverified. No arbitrary generated Python is executed. Functional code tests and broader factual verification require additional validated test cases and an isolated execution environment; not supplied by this upgrade.

## Research method

Each run snapshots tasks, dataset hash, requested model environment settings, judge selection, rubric, repeat counts and ordering seed. Provider defaults otherwise apply; exact deterministic replay is not guaranteed. All three generation providers are attempted; missing keys/errors remain visible. Judge calls score multiple anonymous responses together. Original presentation is seeded and shuffled; optional reversal is recorded independently. Only full sets of successful original judge ratings contribute to aggregate quality. Reverse scores are used for order sensitivity. Same-provider self-preference can be investigated from exported judge/provider labels; no causal conclusion follows from score differences alone. No fabricated data seeded.

Dashboard filters by provider, domain and interactive/controlled mode. Charts use Chart.js from a CDN; tables remain usable without it. Paired tests are restricted to one completed batch run, average repetitions within tasks and retain tasks with all selected models scored. Friedman and pairwise Wilcoxon with Holm adjustment are exploratory; inspect missingness, task independence, difficulty and assumptions before interpreting. Agreement uses matched-response Spearman correlations and mean absolute differences, not proof of validity. Costs include generation only. Independent check averages may mix different checks; interpret by method, not as universal correctness. JSON export is the full canonical record; CSV/XLSX are observation-oriented (Excel cell length limits apply). Existing V3 database tables remain untouched; new analytics use only V4 research observations.

## Validation status

Offline pure-Python tests and syntax compilation were run during packaging. Django and provider SDK runtime integration, migrations, browser layout and live calls require local testing because the packaging environment lacks Django and cannot install it. The mocked workflow test is included for local execution. No live research experiment was performed.
