"""Stage 3B: email an alert after a scan, using Gmail SMTP."""
import os
import smtplib
from email.message import EmailMessage

DASHBOARD_URL = "http://127.0.0.1:8000"


def send_alert(site: str, report: list[dict]) -> str:
    """Email the findings. Returns a short status line for the dashboard."""
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_APP_PASSWORD", "").replace(" ", "")
    if not (user and password):
        return "Email is not set up"
    if not report:
        return "No issues, so no email sent"
    lines = [f"[{item['severity'].upper()}] {item['issue']}\n  {item['where']}" for item in report]
    message = EmailMessage()
    message["Subject"] = f"Self-Healing Agent: {len(report)} issue(s) found"
    message["From"] = user
    message["To"] = os.environ.get("ALERT_TO") or user
    message.set_content(
        f"Site: {site}\n\n" + "\n\n".join(lines)
        + f"\n\nReview on the PC running the agent: {DASHBOARD_URL}\n"
    )
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            server.login(user, password)
            server.send_message(message)
    except (smtplib.SMTPException, OSError, ValueError) as error:
        return f"Email failed ({type(error).__name__})"
    return "Email sent"
