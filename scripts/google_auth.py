#!/usr/bin/env python3
#
# Generate separate token files for Gmail and Calendar OAuth.
# Run on the HOST (not inside Docker) — opens a browser for Google consent.
#
# Usage:
#     python scripts/google_auth.py           # Generate both tokens
#     python scripts/google_auth.py gmail     # Gmail only
#     python scripts/google_auth.py calendar  # Calendar only
#

import sys
from os import getenv
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow  # type: ignore[import-untyped]

ROOT = Path(__file__).parent.parent

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.compose",
]

CALENDAR_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
]

TOKENS = {
    "gmail": (GMAIL_SCOPES, ROOT / "token_gmail.json"),
    "calendar": (CALENDAR_SCOPES, ROOT / "token_calendar.json"),
}

client_config = {
    "installed": {
        "client_id": getenv("GOOGLE_CLIENT_ID"),
        "client_secret": getenv("GOOGLE_CLIENT_SECRET"),
        "project_id": getenv("GOOGLE_PROJECT_ID"),
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "redirect_uris": ["http://localhost:8080/"],
    }
}

if not client_config["installed"]["client_id"]:
    raise SystemExit("GOOGLE_CLIENT_ID not set. Export Google env vars first.")


def generate_token(name: str, scopes: list, token_path: Path) -> None:
    print(f"\n--- {name.title()} ---")
    print(f"Scopes: {scopes}")
    print("Opening browser for Google consent...")
    flow = InstalledAppFlow.from_client_config(client_config, scopes)
    # prompt='consent' forces Google to return a refresh_token even on re-auth
    creds = flow.run_local_server(port=8080, bind_addr="localhost", prompt="consent")
    token_path.write_text(creds.to_json())
    print(f"Token saved to: {token_path}")


# Which tokens to generate
targets = sys.argv[1:] if len(sys.argv) > 1 else list(TOKENS.keys())

for target in targets:
    if target not in TOKENS:
        print(f"Unknown target: {target}. Choose from: {list(TOKENS.keys())}")
        sys.exit(1)
    scopes, path = TOKENS[target]
    generate_token(target, scopes, path)

print("\nDone.")
