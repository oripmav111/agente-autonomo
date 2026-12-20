import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.openrouter_client import complete, redact_secrets


SYSTEM_PROMPT = (
    "Escribe un solo borrador útil y honesto usando el tema que entrega el usuario. "
    "No inventes hechos, ofertas ni testimonios. No generes spam, mensajes masivos, "
    "solicitudes de likes, comentarios ni contenido para contactar usuarios sin permiso. "
    "No publiques ni envíes el resultado."
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera un único borrador de contenido; nunca lo publica."
    )
    parser.add_argument("prompt", nargs="*", help="Tema e instrucciones para un borrador.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Termina sin llamar a OpenRouter ni crear archivos.",
    )
    args = parser.parse_args()

    prompt = redact_secrets(" ".join(args.prompt).strip())
    if not prompt:
        parser.error("Indica un tema para generar un borrador.")
    if len(prompt) > 4_000:
        parser.error("El prompt no puede superar 4.000 caracteres.")
    if args.dry_run:
        print("Dry-run: no se llamó a OpenRouter y no se generó ni publicó contenido.")
        return 0

    try:
        draft = complete(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            max_tokens=1200,
        )
    except RuntimeError as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1

    print(draft)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
