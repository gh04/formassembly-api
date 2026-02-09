"""
Shared API client for FormAssembly.

Provides a thin wrapper around requests that:
  - Reads config from .env
  - Attaches the OAuth2 access token to every request
  - Returns parsed JSON/XML text
  - Saves responses to the output/ directory

Usage:
    from api_client import fa_get, save_output, OUTPUT_FORMAT
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

from auth import get_access_token

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_SCRIPT_DIR = Path(__file__).resolve().parent
_OUTPUT_DIR = _SCRIPT_DIR / "output"
_OUTPUT_DIR.mkdir(exist_ok=True)

load_dotenv(_SCRIPT_DIR / ".env")

BASE_URL = os.getenv("FA_BASE_URL", "").rstrip("/")
OUTPUT_FORMAT = os.getenv("FA_OUTPUT_FORMAT", "json").lower()

# Validate
if OUTPUT_FORMAT not in ("json", "xml"):
    print(f"WARNING: FA_OUTPUT_FORMAT={OUTPUT_FORMAT!r} is not supported. Falling back to json.")
    OUTPUT_FORMAT = "json"


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def fa_get(path: str, params: dict | None = None, admin: bool = False) -> requests.Response:
    """
    Perform an authenticated GET against the FormAssembly API.

    *path* should look like ``/api_v1/forms/index`` (no format extension).
    The output format extension (.json / .xml) is appended automatically.

    Set *admin=True* to hit the ``/admin/`` prefixed endpoints.
    """
    token = get_access_token()

    if admin:
        url = f"{BASE_URL}/admin{path}.{OUTPUT_FORMAT}"
    else:
        url = f"{BASE_URL}{path}.{OUTPUT_FORMAT}"

    all_params = {"access_token": token}
    if params:
        all_params.update(params)

    resp = requests.get(url, params=all_params)
    resp.raise_for_status()
    return resp


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def save_output(data, filename: str) -> Path:
    """
    Save *data* to ``output/<filename>.<format>``.

    *data* can be a dict/list (will be JSON-serialised) or a raw string.
    Returns the path to the written file.
    """
    ext = OUTPUT_FORMAT
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = _OUTPUT_DIR / f"{filename}_{ts}.{ext}"

    if isinstance(data, (dict, list)):
        out_path.write_text(json.dumps(data, indent=2))
    else:
        out_path.write_text(str(data))

    print(f"Saved: {out_path}")
    return out_path


def pretty_print(data) -> None:
    """Print data to stdout in a human-readable way."""
    if isinstance(data, (dict, list)):
        print(json.dumps(data, indent=2))
    else:
        print(data)
