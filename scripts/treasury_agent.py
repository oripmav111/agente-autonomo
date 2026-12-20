from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, read_json, write_json


def plan(*, dry_run: bool = False) -> dict:
    assert_not_root()
    income = read_json("INGRESOS.json", {"entries": [], "verified_usd": 0.0})
    verified = income.get("verified_usd", 0.0) if isinstance(income, dict) else 0.0
    if not isinstance(verified, (int, float)):
        verified = 0.0
    proposals = [{
        "id": "upgrade-zero-cost",
        "description": "Continuar en herramientas gratuitas sin compras.",
        "cost_usd": 0.0,
        "approved": False,
    }]
    if dry_run:
        return {"dry_run": True, "writes": False, "verified_usd": verified, "proposals": proposals}
    write_json("TREASURY_PLAN.json", {"verified_usd": verified, "proposals": proposals})
    append_log("Tesorería: propuesta $0; ningún gasto ni proveedor pago.")
    return {"verified_usd": verified, "proposals": proposals}


def main() -> int:
    parser = argparse.ArgumentParser(description="Calcula propuestas de tesorería sin gastar.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(plan(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Tesorería: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
