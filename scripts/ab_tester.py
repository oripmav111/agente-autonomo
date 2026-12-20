from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, write_json


def create_variants(*, title: str = "", cta: str = "", dry_run: bool = False) -> dict:
    assert_not_root()
    result = {
        "variante_a": {"title": title[:200] or "Borrador A", "cta": cta[:200] or "Revisar"},
        "variante_b": {"title": title[:200] or "Borrador B", "cta": cta[:200] or "Más información"},
        "published": False,
        "status": "PENDIENTE_APROBACION",
    }
    if dry_run:
        return {"dry_run": True, "writes": False, "variants": result}
    write_json("AB_VARIANTS.json", result)
    append_log("A/B: variantes locales creadas; ninguna publicación.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea variantes A/B sin publicar.")
    parser.add_argument("--title", default="")
    parser.add_argument("--cta", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(create_variants(title=args.title, cta=args.cta, dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"A/B: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
