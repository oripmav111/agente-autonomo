from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, write_json


def record(*, event: str = "", dry_run: bool = False) -> dict:
    assert_not_root()
    if event and len(event) > 200:
        raise ValueError("El evento excede el límite.")
    if dry_run:
        return {"dry_run": True, "event": event, "writes": False}
    record = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "event": event or "unknown",
        "source": "own-local",
    }
    append_log(f"Conversión propia: {record['event']}; sin analítica externa.")
    write_json("CONVERSION_EVENTS.json", {"events": [record]})
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description="Registra eventos propios sin terceros.")
    parser.add_argument("--event", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(record(event=args.event, dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Conversión: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
