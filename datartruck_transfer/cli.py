from __future__ import annotations

import json
import os
import sys

from .orienteld_client import OrienteldAPIError, OrienteldClient


def main() -> int:
    user = os.environ.get("ORIENTELD_USER")
    password = os.environ.get("ORIENTELD_PASSWORD")
    company = os.environ.get("ORIENTELD_COMPANY")

    if not user or not password:
        print(
            "Set ORIENTELD_USER and ORIENTELD_PASSWORD (and optionally ORIENTELD_COMPANY) "
            "environment variables before running this script.",
            file=sys.stderr,
        )
        return 1

    client = OrienteldClient()
    try:
        client.authenticate(user, password, company=company)
        result = {
            "drivers": client.get_drivers(limit=10),
            "vehicles": client.get_vehicles(limit=10),
        }
    except OrienteldAPIError as exc:
        print(f"API error {exc.status_code}: {exc.payload}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
