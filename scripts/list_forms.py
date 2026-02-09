#!/usr/bin/env python3
"""
List all forms in the authenticated user's FormAssembly account.

Usage:
    python list_forms.py              # list all forms, save to output/
    python list_forms.py --admin      # list ALL forms in the instance (admin only)

Output is saved to output/forms_<timestamp>.<json|xml>
"""

import argparse
import sys

from api_client import fa_get, save_output, pretty_print, OUTPUT_FORMAT


def fetch_forms(admin: bool = False) -> list | str:
    """Return the forms list from FormAssembly."""
    if admin:
        resp = fa_get("/api_v1/forms/index", admin=True)
    else:
        resp = fa_get("/api_v1/forms/index")

    if OUTPUT_FORMAT == "json":
        return resp.json()
    return resp.text


def main() -> None:
    parser = argparse.ArgumentParser(description="List FormAssembly forms.")
    parser.add_argument("--admin", action="store_true",
                        help="Use the admin endpoint to list ALL forms in the instance.")
    args = parser.parse_args()

    print(f"Fetching forms (admin={args.admin}) ...")
    data = fetch_forms(admin=args.admin)

    pretty_print(data)
    save_output(data, "forms")

    # Quick summary for JSON
    if OUTPUT_FORMAT == "json" and isinstance(data, dict) and "Forms" in data:
        count = len(data["Forms"])
        print(f"\nTotal forms: {count}")


if __name__ == "__main__":
    main()
