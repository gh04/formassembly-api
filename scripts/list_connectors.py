#!/usr/bin/env python3
"""
List connector definitions for all forms in the account.

Behaviour is controlled by FA_CONNECTOR_DETAIL in .env (or --detail flag):
  list  — Fetch connector index per form (IDs, names). User-level endpoint.
  full  — Also fetch the full encoded definition for each connector. Admin endpoint.

Usage:
    python list_connectors.py                   # uses FA_CONNECTOR_DETAIL from .env
    python list_connectors.py --detail full     # override to full definitions
    python list_connectors.py --detail list     # override to list only
    python list_connectors.py --form 12345      # single form instead of all forms

Output is saved to output/connectors_<timestamp>.<json|xml>
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from api_client import fa_get, save_output, pretty_print, OUTPUT_FORMAT

load_dotenv(Path(__file__).resolve().parent / ".env")

CONNECTOR_DETAIL = os.getenv("FA_CONNECTOR_DETAIL", "full").lower()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fetch_forms() -> list[dict]:
    """Return the list of forms (JSON parsed) so we can iterate over IDs."""
    resp = fa_get("/api_v1/forms/index")
    data = resp.json()
    forms = data.get("Forms", [])
    return [f["Form"] for f in forms if "Form" in f]


def fetch_connector_index(form_id: str) -> list:
    """Return connector list for a single form."""
    resp = fa_get(f"/api_v1/connectors/index/{form_id}")
    if OUTPUT_FORMAT == "json":
        return resp.json()
    return resp.text


def fetch_connector_definition(connector_id: str):
    """Return full connector definition (admin endpoint)."""
    resp = fa_get(f"/api_v1/connectors/view/{connector_id}", admin=True)
    if OUTPUT_FORMAT == "json":
        return resp.json()
    return resp.text


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="List FormAssembly connector definitions.")
    parser.add_argument("--detail", choices=["list", "full"], default=None,
                        help="Override FA_CONNECTOR_DETAIL from .env.")
    parser.add_argument("--form", type=str, default=None,
                        help="Fetch connectors for a single form ID instead of all forms.")
    args = parser.parse_args()

    detail = args.detail or CONNECTOR_DETAIL

    # Build the list of form IDs to process
    if args.form:
        form_ids = [args.form]
        print(f"Fetching connectors for form {args.form} (detail={detail}) ...")
    else:
        print("Fetching all forms to enumerate connectors ...")
        forms = fetch_forms()
        form_ids = [f["id"] for f in forms]
        print(f"Found {len(form_ids)} forms.\n")

    results = []

    for form_id in form_ids:
        print(f"  Form {form_id}: fetching connector index ...")
        index_data = fetch_connector_index(form_id)

        entry = {
            "form_id": form_id,
            "connectors_index": index_data,
        }

        # If full detail requested, fetch each connector's definition
        if detail == "full" and OUTPUT_FORMAT == "json" and isinstance(index_data, dict):
            connectors = index_data.get("Connectors", [])
            definitions = []
            for c in connectors:
                connector = c.get("Connector", c)
                cid = connector.get("id")
                if cid:
                    print(f"    Connector {cid}: fetching full definition ...")
                    defn = fetch_connector_definition(cid)
                    definitions.append(defn)
            entry["connector_definitions"] = definitions

        results.append(entry)

    # Output
    if OUTPUT_FORMAT == "json":
        pretty_print(results)
        save_output(results, "connectors")
    else:
        # For XML, concatenate raw text blocks
        combined = "\n".join(
            f"<!-- Form {r['form_id']} -->\n{r['connectors_index']}"
            for r in results
        )
        print(combined)
        save_output(combined, "connectors")

    total_connectors = sum(
        len(r.get("connector_definitions", r.get("connectors_index", {}).get("Connectors", [])))
        for r in results
    ) if OUTPUT_FORMAT == "json" else "N/A"
    print(f"\nDone. Processed {len(form_ids)} forms, {total_connectors} connectors.")


if __name__ == "__main__":
    main()
