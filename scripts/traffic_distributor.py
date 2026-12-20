from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, read_json, write_json


def prepare(*, dry_run: bool = False) -> dict:
    assert_not_root()
    opportunities = read_json("OPORTUNIDADES.json", {"opportunities": []})
    items = opportunities.get("opportunities", []) if isinstance(opportunities, dict) else []
    drafts = []
    for item in items[:10]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", ""))[:160]
        if title:
            drafts.append({
                "title": title,
                "channel": "social-borrador",
                "status": "PENDIENTE_APROBACION",
                "published": False,
            })
    if dry_run:
        return {"dry_run": True, "draft_count": len(drafts), "writes": False}
    write_json("TRAFFIC_DRAFTS.json", {"drafts": drafts})
    append_log(f"Tráfico: {len(drafts)} borradores locales; publicación deshabilitada.")
    return {"prepared": len(drafts)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara tráfico sin publicar.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(prepare(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Tráfico: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
