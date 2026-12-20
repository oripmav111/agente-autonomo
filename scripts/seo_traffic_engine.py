from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, read_text, write_text


def render(*, base_url: str = "") -> str:
    safe_base = base_url if base_url.startswith("https://") else ""
    canonical = f'  <link rel="canonical" href="{safe_base}/">\n' if safe_base else ""
    return (
        "<!doctype html>\n<html lang=\"es\">\n<head>\n"
        "  <meta charset=\"utf-8\">\n"
        "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "  <meta name=\"description\" content=\"Panel local de oportunidades verificables y revisables\">\n"
        f"{canonical}"
        "  <title>JARVIS - Oportunidades verificables</title>\n"
        "</head>\n<body>\n"
        "<main><h1>JARVIS</h1><p>Oportunidades, borradores y resultados requieren revisión humana.</p>"
        "<p><a href=\"dashboard/index.html\">Abrir dashboard</a></p>"
        f"<small>Actualizado: {datetime.now(timezone.utc).date().isoformat()}</small></main>\n"
        "</body>\n</html>\n"
    )


def update(*, dry_run: bool = False, base_url: str = "") -> dict:
    content = render(base_url=base_url)
    if dry_run:
        return {"dry_run": True, "writes": False, "bytes": len(content.encode("utf-8"))}
    write_text("site/index.html", content)
    append_log("SEO: sitio estático local actualizado; no publicado.")
    return {"updated": "site/index.html", "bytes": len(content.encode("utf-8"))}


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera un sitio estático sin publicar.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--base-url", default="")
    args = parser.parse_args()
    try:
        assert_not_root()
        print(update(dry_run=args.dry_run, base_url=args.base_url))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"SEO: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
