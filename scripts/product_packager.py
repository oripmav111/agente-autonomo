from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import ROOT, append_log, assert_not_root, safe_path


def package_draft(draft_path: str, *, dry_run: bool = False) -> dict:
    assert_not_root()
    relative = Path(draft_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("El borrador debe estar dentro del repositorio.")
    if dry_run:
        output = safe_path("products/draft-dry-run.zip")
        return {"dry_run": True, "would_create": output.relative_to(ROOT).as_posix()}
    source = safe_path(relative.as_posix())
    if not source.is_file() or source.suffix != ".md":
        raise ValueError("El borrador no existe o no es Markdown.")
    if not source.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("El borrador esta fuera del repositorio.")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    output = safe_path(f"products/draft-{digest}.zip")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.is_symlink():
        raise RuntimeError("No se empaqueta sobre un enlace.")
    manifest = {
        "draft": relative.as_posix(),
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "PENDIENTE_APROBACION_HUMANA",
        "publishing": False,
    }
    temporary = output.with_name(f".{output.name}.tmp")
    if temporary.is_symlink():
        raise RuntimeError("No se usa un temporal simbolico.")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(relative.name, source.read_bytes())
        archive.writestr("MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(output)
    append_log(f"Productos: paquete local creado para {relative.name}; no publicado.")
    return {"created": True, "path": output.relative_to(ROOT).as_posix()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Empaqueta borradores locales sin publicar ni cobrar.")
    parser.add_argument("draft")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(package_draft(args.draft, dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Product packager: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
