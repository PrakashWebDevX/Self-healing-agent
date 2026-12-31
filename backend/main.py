"""Stage 3A: local dashboard. Run: uvicorn main:app --app-dir backend"""
import sys
from pathlib import Path
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "agents")]

import db
from heal import HealError, fix_for, open_pull_request
from diagnose import diagnose, load_env
from notify import send_alert
from ownership import check_ownership
from scanner import scan

load_env()
app = FastAPI()
# There is no login yet, so only accept requests addressed to this computer
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


def from_dashboard(x_agent: str = Header("")):
    # Other websites cannot send this header to your local app
    if x_agent != "dashboard":
        raise HTTPException(403, "Use the dashboard")


class ScanRequest(BaseModel):
    url: str


class Decision(BaseModel):
    status: Literal["approved", "rejected"]


@app.get("/")
def home():
    return FileResponse(HERE / "index.html")


@app.get("/api/issues")
def issues():
    items = db.list_issues()
    for item in items:
        fix = fix_for(item)
        item["auto_fix"] = f"{fix[0]}: {fix[1]}" if fix else ""
    return items


@app.post("/api/scan", dependencies=[Depends(from_dashboard)])
def run_scan(body: ScanRequest):
    url = body.url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(400, "Start the URL with http:// or https://")
    problem = check_ownership(url)
    if problem:
        raise HTTPException(403, problem)
    try:
        found = scan(url)
    except (httpx.HTTPError, httpx.InvalidURL) as error:
        raise HTTPException(400, f"Could not open the site: {error}")
    warning = ""
    report = found
    if found:
        try:
            report = diagnose(found[:20]) + found[20:]
        except (httpx.HTTPError, RuntimeError, ValueError, KeyError) as error:
            warning = f"Saved without AI advice: {error}"
    db.save_scan(url, report)
    email = send_alert(url, report)
    return {"count": len(report), "warning": warning, "email": email}


@app.post("/api/issues/{issue_id}", dependencies=[Depends(from_dashboard)])
def decide(issue_id: int, body: Decision):
    item = db.get_issue(issue_id)
    if not item:
        raise HTTPException(404, "Issue not found")
    if item["status"] != "pending":
        raise HTTPException(409, "Already decided")
    pr_url = ""
    if body.status == "approved" and fix_for(item):
        try:
            pr_url = open_pull_request(item)
        except (HealError, httpx.HTTPError, ValueError, KeyError) as error:
            raise HTTPException(400, str(error))  # stays pending so you can retry
    db.set_status(issue_id, body.status)
    return {"ok": True, "pr_url": pr_url}
