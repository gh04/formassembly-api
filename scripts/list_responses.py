#!/usr/bin/env python3
"""
View response data for FormAssembly forms.

Behaviour is controlled by FA_RESPONSES_MODE in .env (or --mode flag):
  count  — Show response counts from the forms/index metadata (no extra API call).
  export — Export full response data via the responses/export endpoint.

Usage:
    python list_responses.py                        # count for ALL forms
    python list_responses.py --mode export --form 12345  # export one form
    python list_responses.py --mode export          # export ALL forms (one file each)
    python list_responses.py --form 12345           # count for one form

Optional filters (export mode only):
    --date-from 01/01/2024
    --date-to   12/31/2024
    --filter    all          # include incomplete responses
    --page      1
    --page-size 200

Output is saved to output/responses_<timestamp>.<json|xml>
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from api_client import fa_get, save_output, pretty_print, OUTPUT_FORMAT

load_dotenv(Path(__file__).resolve().parent / ".env")

RESPONSES_MODE = os.getenv("FA_RESPONSES_MODE", "count").lower()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fetch_forms_metadata() -> list[dict]:
    """Return parsed form list with aggregate metadata."""
    resp = fa_get("/api_v1/forms/index")
    data = resp.json()
    forms = data.get("Forms", [])
    return [f["Form"] for f in forms if "Form" in f]


def fetch_response_export(form_id: str, extra_params: dict | None = None):
    """Export responses for a single form."""
    resp = fa_get(f"/api_v1/responses/export/{form_id}", params=extra_params)
    if OUTPUT_FORMAT == "json":
        return resp.json()
    return resp.text


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def print_counts(forms: list[dict]) -> None:
    """Print a table of response counts per form."""
    header = f"{'Form ID':<10} {'Name':<45} {'Responses':>10} {'Submitted':>10} {'Saved':>8} {'Unread':>8} {'Dropout':>8}"
    print(header)
    print("-" * len(header))

    for f in forms:
        meta = f.get("Aggregate_metadata", {})
        print(
            f"{f.get('id', '?'):<10} "
            f"{f.get('name', '')[:44]:<45} "
            f"{meta.get('response_count', '-'):>10} "
            f"{meta.get('submitted_count', '-'):>10} "
            f"{meta.get('saved_count', '-'):>8} "
            f"{meta.get('unread_count', '-'):>8} "
            f"{meta.get('dropout_rate', '-'):>8}"
        )

    total = sum(int(f.get("Aggregate_metadata", {}).get("response_count", 0)) for f in forms)
    print(f"\nTotal responses across all forms: {total}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="View FormAssembly response data.")
    parser.add_argument("--mode", choices=["count", "export"], default=None,
                        help="Override FA_RESPONSES_MODE from .env.")
    parser.add_argument("--form", type=str, default=None,
                        help="Target a single form ID.")
    parser.add_argument("--date-from", type=str, default=None,
                        help="Export filter: start date (MM/DD/YYYY).")
    parser.add_argument("--date-to", type=str, default=None,
                        help="Export filter: end date (MM/DD/YYYY).")
    parser.add_argument("--filter", type=str, default=None,
                        help="Export filter: 'all' to include incomplete responses.")
    parser.add_argument("--page", type=int, default=None,
                        help="Export: page number.")
    parser.add_argument("--page-size", type=int, default=None,
                        help="Export: responses per page (default 200).")
    args = parser.parse_args()

    mode = args.mode or RESPONSES_MODE

    # ---- COUNT MODE ----
    if mode == "count":
        print("Fetching form metadata for response counts ...\n")
        forms = fetch_forms_metadata()

        if args.form:
            forms = [f for f in forms if str(f.get("id")) == str(args.form)]
            if not forms:
                print(f"Form {args.form} not found in account.")
                sys.exit(1)

        print_counts(forms)

        # Also save the raw data
        save_output(forms, "response_counts")
        return

    # ---- EXPORT MODE ----
    extra_params = {}
    if args.date_from:
        extra_params["date_from"] = args.date_from
    if args.date_to:
        extra_params["date_to"] = args.date_to
    if args.filter:
        extra_params["filter"] = args.filter
    if args.page is not None:
        extra_params["page"] = args.page
    if args.page_size is not None:
        extra_params["page_size"] = args.page_size

    if args.form:
        form_ids = [args.form]
    else:
        print("Fetching all forms to export responses ...")
        forms = fetch_forms_metadata()
        form_ids = [f["id"] for f in forms]
        print(f"Found {len(form_ids)} forms.\n")

    for form_id in form_ids:
        print(f"Exporting responses for form {form_id} ...")
        data = fetch_response_export(form_id, extra_params or None)
        pretty_print(data)
        save_output(data, f"responses_form_{form_id}")

    print(f"\nDone. Exported responses for {len(form_ids)} form(s).")


if __name__ == "__main__":
    main()
