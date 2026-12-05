# LLM Research Lab — Local evaluator edition
Based on llmbench_env_ready.zip, retaining its Django templates and styling. Fresh database (no previous experimental records or credentials). Python 3.12 recommended.

## Windows CMD
Install Ollama for Windows, then `ollama pull qwen2.5:3b`. Extract this ZIP and open CMD in the extracted folder containing manage.py.

```
py -3.12 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
notepad .env
python manage.py migrate
python manage.py runserver
```
Open http://127.0.0.1:8000/local/ for fully local evaluation of pasted answers. No commercial API keys needed. Main comparison at / still needs generation keys and valid provider model IDs in .env. Those inherited IDs/prices are not verified; update before use. Select Local Ollama judge or configured judges. Local judges evaluate each candidate separately; order tests are not directly comparable to joint commercial judging. Local inference can be slow. Keep server bound to localhost. JSON download contains latest successful standalone evaluation in the browser session; comparison history uses SQLite. Standalone results are not included in comparison analytics. No model weights included; Ollama downloads them separately. Training preparation is in training/README.md; no fine-tuned weights or completed training claimed.
