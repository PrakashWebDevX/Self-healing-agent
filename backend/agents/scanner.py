"""Stage 1: find broken links and missing security headers.

Usage: python scanner.py https://your-site.com
Scan only sites you own or have permission to test.
"""
import sys
from urllib.parse import urldefrag, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

SECURITY_HEADERS = [
    "content-security-policy",
    "strict-transport-security",
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
]
MAX_LINKS = 50


def extract_links(base_url: str, html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    for tag in soup.find_all("a", href=True):
        url, _ = urldefrag(urljoin(base_url, tag["href"].strip()))
        if urlparse(url).scheme in ("http", "https"):
            links.add(url)
    return sorted(links)


def missing_headers(headers) -> list[str]:
    present = {name.lower() for name in headers}
    return [name for name in SECURITY_HEADERS if name not in present]


def check_link(client: httpx.Client, url: str) -> tuple[str, str] | None:
    """Return (severity, problem), or None if the link works."""
    for attempt in range(2):
        try:
            # stream() reads the status without downloading the whole body
            with client.stream("GET", url) as response:
                code = response.status_code
            break
        except (httpx.HTTPError, httpx.InvalidURL) as error:
            if attempt == 1:
                return "low", f"Could not verify, check manually ({type(error).__name__})"
    if code in (401, 403, 429, 999):
        return "low", f"Could not verify, site may block bots (HTTP {code})"
    if code >= 400:
        return "high", f"Broken link: HTTP {code}"
    return None


def scan(url: str) -> list[dict]:
    issues = []
    headers = {"User-Agent": "SelfHealingAgent/0.1"}
    with httpx.Client(follow_redirects=True, timeout=20, headers=headers) as client:
        page = client.get(url)
        if page.status_code >= 400:
            return [{"severity": "high", "issue": f"Page returned HTTP {page.status_code}", "where": url}]

        for name in missing_headers(page.headers):
            issues.append({"severity": "medium", "issue": f"Missing header: {name}", "where": url})

        links = extract_links(str(page.url), page.text)
        for link in links[:MAX_LINKS]:
            problem = check_link(client, link)
            if problem:
                severity, message = problem
                issues.append({"severity": severity, "issue": message, "where": link})
        if len(links) > MAX_LINKS:
            issues.append({"severity": "low", "issue": f"Only {MAX_LINKS} of {len(links)} links checked", "where": url})
    return issues


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python scanner.py https://your-site.com")
    try:
        results = scan(sys.argv[1])
    except (httpx.HTTPError, httpx.InvalidURL) as error:
        sys.exit(f"Could not open the site: {error}")
    for item in results:
        print(f"[{item['severity'].upper()}] {item['issue']} -> {item['where']}")
    print(f"\n{len(results)} issue(s) found")