"""SQLite storage for issues."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_FILE = Path(__file__).resolve().parents[1] / "agent.db"
FIELDS = ("severity", "issue", "location", "cause", "fix", "code")


@contextmanager
def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    try:
        with conn:  # commits on success
            conn.execute(
                "CREATE TABLE IF NOT EXISTS issues (id INTEGER PRIMARY KEY, owner_id TEXT DEFAULT 'me',"
                " site TEXT, severity TEXT, issue TEXT, location TEXT, cause TEXT, fix TEXT, code TEXT,"
                " status TEXT DEFAULT 'pending', created TEXT DEFAULT CURRENT_TIMESTAMP)"
            )
            yield conn
    finally:
        conn.close()


def save_scan(site: str, report: list[dict]) -> None:
    with connect() as conn:
        # A new scan replaces the old undecided items for the same site
        conn.execute("DELETE FROM issues WHERE site = ? AND status = 'pending'", (site,))
        for item in report:
            row = {**item, "location": item["where"]}
            values = [site] + [str(row.get(name) or "") for name in FIELDS]
            conn.execute(
                f"INSERT INTO issues (site, {', '.join(FIELDS)}) VALUES ({', '.join('?' * len(values))})", values
            )


def list_issues() -> list[dict]:
    with connect() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM issues ORDER BY id DESC")]


def get_issue(issue_id: int) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
        return dict(row) if row else None


def set_status(issue_id: int, status: str) -> bool:
    with connect() as conn:
        return conn.execute("UPDATE issues SET status = ? WHERE id = ?", (status, issue_id)).rowcount == 1
