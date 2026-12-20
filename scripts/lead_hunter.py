from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, read_json, write_text


def prepare(*, dry_run: bool = False) -> dict:
    assert_not_root()
    data = read_json("OPORTUNIDADES.json", {"opportunities": []})
    items = data.get("opportunities", []) if isinstance(data, dict) else []
    eligible = [
        item for item in items
        if isinstance(item, dict)
        and item.get("kind") == "job"
        and item.get("status") == "PENDIENTE_ESTIMACION_HUMANA"
    ]
    if dry_run:
        return {"dry_run": True, "leads": len(eligible), "writes": False}
    count = 0
    for item in eligible[:20]:
        identity = str(item.get("id") or item.get("url") or "")
        if not identity:
            continue
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]
        title = str(item.get("title", "Oportunidad"))[:200]
        body = (
            "# Propuesta para revisión humana\n\n"
            f"- Fuente: {str(item.get('source', 'desconocida'))[:100]}\n"
            f"- Título: {title}\n"
            f"- Enlace: {str(item.get('url', ''))[:2000]}\n"
            "- Estado: BORRADOR; no enviado ni contactado\n"
            "- Datos personales y experiencia: [COMPLETAR HUMANAMENTE]\n"
        )
        write_text(f"drafts/lead-{digest}.md", body)
        count += 1
    append_log(f"Leads: {count} borradores locales; ninguna propuesta enviada.")
    return {"drafts": count}


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea borradores de leads sin contactar.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(prepare(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Lead hunter: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
