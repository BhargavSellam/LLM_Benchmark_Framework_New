# LLM Research Lab V5

V5 retains V4 database schema and batch engine. Four navigation pages use a shared responsive navy header. Playground accepts only prompt and optional file. Judges are configured server-side through PLAYGROUND_JUDGES (default all three); configure valid judge model IDs and keys. No reference is inferred for arbitrary prompts. Research experiments retain configurable judges and reference checks. Dashboard defaults to interactive results; choose controlled experiments for formal research. Advanced tables and charts are expandable. Chart.js requires internet access; summary meters and tables work offline.

## Windows setup
Extract and open the project folder. Use Python 3.12 or your existing compatible environment. `python -m venv .venv`, `.\.venv\Scripts\Activate.ps1`, `pip install -r requirements.txt`, `Copy-Item .env.example .env`. Set actual API keys and model identifiers, and confirmed pricing (blank means unknown). Existing .env files are not included. Do not publish credentials. `python manage.py migrate`, `python manage.py check`, `python manage.py test`, `python manage.py runserver`. For queued batch experiments run `python manage.py run_research` in a second activated terminal. See README_V4.md for dataset format and exports.

## Existing data
Back up the old database and .env before transferring them to this version. No schema change is intended. Old judge feedback cannot be reconstructed automatically; new runs record structured feedback, and old explanations remain readable. V5 records the rubric prompt version; do not pool V4 and V5 results without accounting for different evaluation protocols. Judge explanations are claims, not verified facts. The default three judges increase cost and may leave a response unscored if one fails. API pricing excludes judge and classifier calls. Objective evaluation remains limited to supported exact, numeric and word-count checks; no generated code execution. Local research use only.

## Validation
Offline syntax checks and standalone metric/feedback checks are possible without Django. Full Django test suite, browser layout and live providers require local validation. No sample research results are injected.
