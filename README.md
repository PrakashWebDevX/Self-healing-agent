<div align="center">

# 🛠️ Self-Healing Website Agent

**Finds website problems, explains them with AI, and opens a pull request after you approve.**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq-F55036)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

<img src="docs/flow.svg" alt="Scan, diagnose, email, approve, pull request, merge" width="100%">

</div>

## ✨ Features
- 🔎 Finds broken links and missing security headers
- 🤖 Explains each issue with a suggested fix
- 📧 Sends email alerts
- ✅ Waits for your approval
- 🔀 Opens a GitHub pull request. It never merges by itself
- 🔐 Scans only sites whose ownership is verified from the dashboard

## 📸 Dashboard
![Dashboard](docs/dashboard.png)

## 🚀 Quick start (Windows)
    py -m venv .venv
    .venv\Scripts\python -m pip install -r backend/requirements.txt
    copy .env.example .env
    .venv\Scripts\python -m uvicorn main:app --app-dir backend

Open http://127.0.0.1:8000

## ⚙️ Settings (`.env`)
| Name | Used for |
|---|---|
| `GROQ_API_KEY` | AI diagnosis |
| `SMTP_USER`, `SMTP_APP_PASSWORD` | Email alerts (Gmail app password) |
| `GITHUB_TOKEN`, `GITHUB_REPO` | Pull requests |
| `SITE_URL` | The only site the agent may fix |

## 🩹 What it can fix
Missing `Content-Security-Policy` (basic), `X-Content-Type-Options`, `X-Frame-Options`
and `Referrer-Policy`, in a Netlify `_headers` file. Other issues are report only.

## ⚠️ Limitations
No login yet and no private-network blocking, so run it on your own computer only.

## 🗺️ Roadmap
- [x] Scanner, AI diagnosis, dashboard, email, heal mode
- [x] Site ownership check
- [ ] Login and per-client settings
- [ ] Safe hosting
