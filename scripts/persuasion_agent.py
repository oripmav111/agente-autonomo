from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root

BLOCKED = (
    re.compile(r"\b(?:garantizado|garantiza|te har[aá] rico|100% segura)\b", re.I),
    re.compile(r"\b(?:urgencia ficticia|última oportunidad|solo hoy)\b", re.I),
    re.compile(r"\b(?:culpa|miedo artificial|amenaza)\b", re.I),
)


def validate(text: str) -> dict:
    if not isinstance(text, str):
        raise TypeError("El texto debe ser una cadena.")
    blocked = [pattern.pattern for pattern in BLOCKED if pattern.search(text)]
    return {"allowed": not blocked, "blocked_rules": blocked}


def main() -> int:
    parser = argparse.ArgumentParser(description="Bloquea persuasión engañosa sin publicar.")
    parser.add_argument("--text", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        result = validate(args.text)
        if not args.dry_run:
            append_log(f"Persuasión: {'permitida' if result['allowed'] else 'bloqueada'}.")
        print(result)
        return 0
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        print(f"Persuasión: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
