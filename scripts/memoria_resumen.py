from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts import brain
from scripts.jarvis_common import assert_not_root, read_text, write_text


def _words(value: str, limit: int) -> str:
    words = value.split()
    return " ".join(words[:limit])


def refresh(*, db_path=None) -> dict:
    assert_not_root()
    state = read_text("ESTADO.md", "")
    pending = read_text("PENDIENTES_SEMANA.md", "")
    conversation = read_text("MEMORIA_CONVERSACION.md", "")
    stats = brain.stats(db_path)

    resumen = (
        "# Memoria resumida\n\n"
        f"- Episodios: {stats['counts']['memoria_episodica']}\n"
        f"- Hechos: {stats['counts']['memoria_semantica']}\n"
        f"- Procedimientos: {stats['counts']['memoria_procedural']}\n\n"
        f"{_words(state, 180)}\n\n"
        f"{_words(pending, 220)}\n"
    )
    resumen = _words(resumen, 400) + "\n"
    write_text("MEMORIA_RESUMIDA.md", resumen)

    conversacion = (
        "# Memoria de conversacion\n\n"
        f"{_words(conversation, 500)}\n"
    )
    if len(conversation.split()) == 0:
        conversacion += "- Sin entradas nuevas registradas.\n"
    conversacion = _words(conversacion, 500) + "\n"
    write_text("MEMORIA_CONVERSACION.md", conversacion)
    return {"memory_summary_words": len(resumen.split()), "conversation_words": len(conversacion.split())}


def main() -> int:
    parser = argparse.ArgumentParser(description="Compacta la memoria rapida sin cargar historial completo.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.dry_run:
        print({"dry_run": True, "writes": False})
        return 0
    try:
        print(refresh())
        return 0
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        print(f"Memoria resumen: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
