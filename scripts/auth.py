"""
Shared OAuth2 authentication module for FormAssembly API.

Handles the full OAuth2 authorization-code flow:
  1. Builds the authorization URL and prompts the user to visit it.
  2. Exchanges the authorization code for an access + refresh token.
  3. Persists tokens to a local file (token.json) so subsequent runs
     skip the interactive flow.
  4. Refreshes an expired access token using the stored refresh token.

Usage from other scripts:
    from auth import get_access_token
    token = get_access_token()
"""

import json
import os
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_SCRIPT_DIR = Path(__file__).resolve().parent
_ENV_PATH = _SCRIPT_DIR / ".env"
_TOKEN_PATH = _SCRIPT_DIR / "token.json"

load_dotenv(_ENV_PATH)

CLIENT_ID = os.getenv("FA_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("FA_CLIENT_SECRET", "")
BASE_URL = os.getenv("FA_BASE_URL", "").rstrip("/")
REDIRECT_URI = os.getenv("FA_REDIRECT_URI", "https://localhost/")

AUTH_ENDPOINT = f"{BASE_URL}/oauth/login"
TOKEN_ENDPOINT = f"{BASE_URL}/oauth/access_token"


def _validate_config() -> None:
    missing = []
    if not CLIENT_ID:
        missing.append("FA_CLIENT_ID")
    if not CLIENT_SECRET:
        missing.append("FA_CLIENT_SECRET")
    if not BASE_URL:
        missing.append("FA_BASE_URL")
    if missing:
        print(f"ERROR: Missing required .env values: {', '.join(missing)}")
        print(f"Copy .env.example to .env and fill in your credentials:\n  cp {_SCRIPT_DIR / '.env.example'} {_ENV_PATH}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Token persistence
# ---------------------------------------------------------------------------

def _save_tokens(data: dict) -> None:
    """Write token data to disk."""
    _TOKEN_PATH.write_text(json.dumps(data, indent=2))


def _load_tokens() -> dict | None:
    """Load previously saved token data, or None if unavailable."""
    if _TOKEN_PATH.exists():
        try:
            return json.loads(_TOKEN_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None


# ---------------------------------------------------------------------------
# OAuth2 flows
# ---------------------------------------------------------------------------

def _do_authorization_flow() -> dict:
    """Interactive OAuth2 authorization-code flow (one-time per user)."""
    params = urlencode({
        "type": "web",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
    })
    auth_url = f"{AUTH_ENDPOINT}?{params}"

    print("\n--- FormAssembly OAuth2 Authorization ---")
    print(f"Open this URL in your browser:\n\n  {auth_url}\n")

    # Try to open the browser automatically; harmless if it fails.
    try:
        webbrowser.open(auth_url)
    except Exception:
        pass

    print(f"After authorizing, you will be redirected to {REDIRECT_URI}?code=XXXXXXXXXX")
    code = input("Paste the 'code' value here (without the trailing #): ").strip()

    # Exchange code for tokens
    resp = requests.post(TOKEN_ENDPOINT, data={
        "grant_type": "authorization_code",
        "type": "web_server",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "code": code,
    })
    resp.raise_for_status()
    token_data = resp.json()

    if "access_token" not in token_data:
        print(f"ERROR: Token exchange failed. Response:\n{json.dumps(token_data, indent=2)}")
        sys.exit(1)

    _save_tokens(token_data)
    print("Tokens saved successfully.\n")
    return token_data


def _refresh_access_token(refresh_token: str) -> dict:
    """Use the refresh token to obtain a new access token."""
    resp = requests.post(TOKEN_ENDPOINT, data={
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": refresh_token,
    })
    resp.raise_for_status()
    token_data = resp.json()

    if "access_token" not in token_data:
        print("WARNING: Refresh failed. Re-running authorization flow...")
        return _do_authorization_flow()

    _save_tokens(token_data)
    return token_data


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_access_token(force_new: bool = False) -> str:
    """
    Return a valid access token, going through the OAuth flow only if needed.

    Set *force_new=True* to discard any cached token and re-authenticate.
    """
    _validate_config()

    if not force_new:
        token_data = _load_tokens()
        if token_data and "access_token" in token_data:
            return token_data["access_token"]

    # No cached token — try refresh first, otherwise full flow.
    token_data = _load_tokens()
    if token_data and "refresh_token" in token_data and not force_new:
        token_data = _refresh_access_token(token_data["refresh_token"])
    else:
        token_data = _do_authorization_flow()

    return token_data["access_token"]


if __name__ == "__main__":
    # Quick self-test: run this file directly to authenticate.
    token = get_access_token(force_new="--new" in sys.argv)
    print(f"Access token: {token[:12]}...")
