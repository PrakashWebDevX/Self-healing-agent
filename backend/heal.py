"""Stage 4: open a pull request that adds a missing header to Netlify's _headers file.

Values are fixed here on purpose: AI-written text is never committed. Nothing is merged.
"""
import base64
import os
from urllib.parse import quote, urlparse

import httpx

SAFE_HEADERS = {
    "content-security-policy": ("Content-Security-Policy", "frame-ancestors 'self'; object-src 'none'; base-uri 'self'"),
    "x-content-type-options": ("X-Content-Type-Options", "nosniff"),
    "x-frame-options": ("X-Frame-Options", "SAMEORIGIN"),
    "referrer-policy": ("Referrer-Policy", "strict-origin-when-cross-origin"),
}


class HealError(Exception):
    pass


def fix_for(issue: dict) -> tuple[str, str] | None:
    """Return (header, value) if the agent can fix this issue on your own site."""
    mine = urlparse(os.environ.get("SITE_URL", "")).netloc.lower()
    if not mine or urlparse(issue["site"]).netloc.lower() != mine:
        return None
    return SAFE_HEADERS.get(issue["issue"].removeprefix("Missing header: "))


def add_header(text: str, name: str, value: str) -> str:
    lines = text.splitlines()
    if any(line.strip().lower().startswith(name.lower() + ":") for line in lines):
        raise HealError(f"{name} is already in the file. Check that the change is deployed.")
    new_line = f"  {name}: {value}"
    for index, line in enumerate(lines):
        if line.strip() == "/*":
            lines.insert(index + 1, new_line)
            break
    else:
        lines += ["/*", new_line]
    return "\n".join(lines) + "\n"


def open_pull_request(issue: dict) -> str:
    """Create a branch and a pull request. Returns the pull request URL."""
    token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPO")
    if not (token and repo):
        raise HealError("Add GITHUB_TOKEN and GITHUB_REPO to .env, then restart")
    name, value = fix_for(issue)
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    with httpx.Client(headers=headers, timeout=30) as gh:

        def call(method: str, url: str, **kwargs) -> dict:
            response = gh.request(method, api + url, **kwargs)
            if response.status_code >= 300:
                message = response.json().get("message", "") if response.content else ""
                raise HealError(f"GitHub {response.status_code} on {method} {url or 'repo'}: {message}")
            return response.json()

        base = os.environ.get("GITHUB_BRANCH") or call("GET", "")["default_branch"]
        for path in (os.environ.get("HEADERS_PATH"), "public/_headers", "_headers"):
            if path and gh.get(f"{api}/contents/{quote(path)}", params={"ref": base}).status_code == 200:
                break
        else:
            raise HealError("No _headers file found. Set HEADERS_PATH in .env and check the token's access.")
        file = call("GET", f"/contents/{quote(path)}", params={"ref": base})
        updated = add_header(base64.b64decode(file["content"]).decode("utf-8-sig"), name, value)

        branch = f"agent/add-{name.lower()}"
        sha = call("GET", f"/git/ref/heads/{quote(base)}")["object"]["sha"]
        call("POST", "/git/refs", json={"ref": f"refs/heads/{branch}", "sha": sha})
        title = f"Add {name} header"
        call("PUT", f"/contents/{quote(path)}", json={
            "message": title, "branch": branch, "sha": file["sha"],
            "content": base64.b64encode(updated.encode()).decode(),
        })
        pull = call("POST", "/pulls", json={
            "title": title, "head": branch, "base": base,
            "body": f"Adds `{name}: {value}` to `{path}`.\n\nReview the deploy preview before merging.",
        })
    return pull["html_url"]