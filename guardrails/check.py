from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).absolute().parents[1]
GUARDRAILS = Path(__file__).absolute().parent
EXPECTED_FILES = ("LIMITES.md", "check.py")


def verify() -> list[str]:
    if GUARDRAILS.is_symlink() or GUARDRAILS != ROOT / "guardrails":
        return ["El directorio guardrails no puede ser simbólico ni cambiar de ubicación."]
    hash_file = GUARDRAILS / "HASH.txt"
    if hash_file.is_symlink() or not hash_file.is_file():
        return ["Falta guardrails/HASH.txt o no es un archivo regular."]
    entries = {}
    for line in hash_file.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) != 2 or parts[1] in entries:
            return ["Formato inválido en guardrails/HASH.txt."]
        entries[parts[1]] = parts[0]
    if set(entries) != set(EXPECTED_FILES):
        return ["HASH.txt debe contener exactamente LIMITES.md y check.py."]

    errors = []
    for name in EXPECTED_FILES:
        path = GUARDRAILS / name
        if path.is_symlink() or not path.is_file():
            errors.append(f"Archivo de guardrails no regular: {name}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != entries[name]:
            errors.append(f"Hash inválido: guardrails/{name}")
    return errors


def main() -> int:
    errors = verify()
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Guardrails verificados.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
