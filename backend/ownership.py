"""Stage 5A: a site must serve our token file before it can be scanned."""
import secrets
from urllib.parse import urlparse

import httpx

import db

FILE_PATH = "/.well-known/self-healing-agent.txt"


def token_for(origin: str) -> str:
    with db.connect() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sites (origin TEXT PRIMARY KEY, token TEXT)")
        conn.execute("INSERT OR IGNORE INTO sites VALUES (?, ?)", (origin, secrets.token_urlsafe(24)))
        return conn.execute("SELECT token FROM sites WHERE origin = ?", (origin,)).fetchone()["token"]


def check_ownership(url: str) -> str:
    """Return "" if verified, otherwise instructions. Checked again on every scan."""
    parts = urlparse(url)
    origin = f"{parts.scheme}://{parts.netloc.lower()}"
    token = token_for(origin)
    try:
        # No redirects: the file must be served by this exact site
        response = httpx.get(origin + FILE_PATH, timeout=20)
        if response.status_code == 200 and response.text.strip() == token:
            return ""
    except (httpx.HTTPError, httpx.InvalidURL):
        pass
    return f"Verify that you own this site: publish a file at {origin}{FILE_PATH} containing only {token}"
