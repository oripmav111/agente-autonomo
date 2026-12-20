from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, read_json, write_json


def summary(*, dry_run: bool = False) -> dict:
    assert_not_root()
    data = read_json("INGRESOS.json", {"entries": [], "verified_usd": 0.0})
    entries = data.get("entries", []) if isinstance(data, dict) else []
    verified = sum(
        float(item["amount"])
        for item in entries
        if isinstance(item, dict)
        and item.get("verified_human") is True
        and isinstance(item.get("amount"), (int, float))
    )
    result = {
        "verified_usd": round(verified, 2),
        "projected_usd": 0.0,
        "entries": len(entries),
        "status": "SOLO_INGRESOS_VERIFICADOS",
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if dry_run:
        return {"dry_run": True, "writes": False, "verified_usd": result["verified_usd"]}
    write_json("INGRESOS.json", data)
    append_log(f"Ingresos: {result['verified_usd']:.2f} USD verificados.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Resume solo ingresos verificados.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(summary(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        print(f"Ingresos: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
