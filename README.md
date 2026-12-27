# Self-Healing Website Agent

Stage 1: finds broken links and missing security headers.
Scan only sites you own or have permission to test.

## Run (Windows)
    py -m venv .venv
    .venv\Scripts\python -m pip install -r backend/requirements.txt
    .venv\Scripts\python backend/agents/scanner.py https://your-site.com

## Run (macOS / Linux)
    python3 -m venv .venv
    .venv/bin/python -m pip install -r backend/requirements.txt
    .venv/bin/python backend/agents/scanner.py https://your-site.com
