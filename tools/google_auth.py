"""
Shared Google OAuth2 authentication module.
Imported by tools that need OAuth (Slides, Gmail, Drive).
YouTube tools use the API key from .env instead.
"""

import os
import json
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Project root (one level up from tools/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS_FILE = PROJECT_ROOT / "credentials.json"
TOKEN_FILE = PROJECT_ROOT / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/presentations",   # Google Slides
    "https://www.googleapis.com/auth/gmail.send",       # Gmail send
    "https://www.googleapis.com/auth/drive.file",       # Drive (upload chart images)
]


def get_credentials() -> Credentials:
    """Get valid OAuth2 credentials. Triggers browser auth on first run."""
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"Missing {CREDENTIALS_FILE}. Download OAuth client credentials "
                    "from Google Cloud Console and save as credentials.json in the project root."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json())
        print(f"Token saved to {TOKEN_FILE}")

    return creds


if __name__ == "__main__":
    print("Initializing OAuth credentials...")
    creds = get_credentials()
    print(f"Authenticated successfully. Token valid: {creds.valid}")
