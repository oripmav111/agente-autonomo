from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, write_json


def status(*, dry_run: bool = False) -> dict:
    assert_not_root()
    result = {
        "payment_provider": "NONE",
        "payment_link": "",
        "status": "BLOQUEADO_APROBACION_HUMANA",
        "active": False,
    }
    if dry_run:
        return {"dry_run": True, "writes": False, "status": result["status"]}
    write_json("INCOME_ACTIVATION.json", result)
    append_log("Cobro: activación bloqueada; no existe proveedor ni enlace.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Detecta bloqueos de cobro sin activar pagos.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(status(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Ingreso: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
