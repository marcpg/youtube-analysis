"""
Send an email with the PDF report attached via Gmail API.

Usage:
    python tools/send_email.py [--to recipient@email.com] [--pdf-path .tmp/report.pdf]
"""

import argparse
import base64
import os
import sys
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from dotenv import load_dotenv
from googleapiclient.discovery import build

sys.path.insert(0, str(Path(__file__).resolve().parent))
from google_auth import get_credentials

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def send_email(to: str, subject: str, body_html: str, sender: str,
               pdf_path: Path = None) -> str:
    """Send an HTML email via Gmail API with optional PDF attachment. Returns the message ID."""
    creds = get_credentials()
    gmail = build("gmail", "v1", credentials=creds)

    msg = MIMEMultipart()
    msg["to"] = to
    msg["from"] = sender
    msg["subject"] = subject
    msg.attach(MIMEText(body_html, "html"))

    if pdf_path and pdf_path.exists():
        with open(pdf_path, "rb") as f:
            attachment = MIMEApplication(f.read(), _subtype="pdf")
        attachment.add_header(
            "Content-Disposition", "attachment",
            filename=pdf_path.name,
        )
        msg.attach(attachment)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    result = gmail.users().messages().send(
        userId="me",
        body={"raw": raw},
    ).execute()

    return result["id"]


def build_report_email(report_date: str) -> tuple[str, str]:
    """Build the email subject and HTML body for the weekly report."""
    subject = f"SAP YouTube Analysis — Week of {report_date}"
    body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #333; max-width: 600px;">
        <div style="background: #0070F2; padding: 20px; border-radius: 8px 8px 0 0;">
            <h1 style="color: white; margin: 0; font-size: 22px;">SAP YouTube Trends Report</h1>
            <p style="color: #ADE8F4; margin: 5px 0 0 0;">Week of {report_date}</p>
        </div>
        <div style="padding: 20px; border: 1px solid #e0e0e0; border-top: none; border-radius: 0 0 8px 8px;">
            <p>Your weekly SAP YouTube analysis is ready. The full branded report is attached as a PDF.</p>
            <p>The report includes:</p>
            <ul>
                <li>Top performing videos by views and engagement</li>
                <li>Topic distribution across SAP content areas</li>
                <li>Channel leaderboard and trending keywords</li>
                <li>Content gap analysis with recommendations</li>
                <li>Week-over-week trends</li>
            </ul>
            <p style="color: #888; font-size: 12px; margin-top: 30px;">
                This report was generated automatically by the SAP YouTube Analysis Pipeline.
            </p>
        </div>
    </body>
    </html>
    """
    return subject, body


def main():
    parser = argparse.ArgumentParser(description="Send report email via Gmail")
    parser.add_argument("--to", default=os.getenv("GMAIL_RECIPIENT"),
                        help="Recipient email (default: GMAIL_RECIPIENT from .env)")
    parser.add_argument("--pdf-path", default=str(PROJECT_ROOT / ".tmp" / "report.pdf"),
                        help="Path to PDF report to attach")
    parser.add_argument("--report-date", help="Report date (default: today)")
    args = parser.parse_args()

    sender = os.getenv("GMAIL_SENDER")
    if not sender:
        print("ERROR: GMAIL_SENDER not set in .env")
        sys.exit(1)
    if not args.to:
        print("ERROR: No recipient. Set GMAIL_RECIPIENT in .env or use --to")
        sys.exit(1)

    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        print(f"ERROR: PDF report not found at {pdf_path}")
        sys.exit(1)

    from datetime import datetime
    report_date = args.report_date or datetime.now().strftime("%Y-%m-%d")

    subject, body = build_report_email(report_date)

    print(f"Sending report to {args.to} with PDF attachment...")
    msg_id = send_email(args.to, subject, body, sender, pdf_path)
    print(f"Email sent successfully! Message ID: {msg_id}")


if __name__ == "__main__":
    main()
