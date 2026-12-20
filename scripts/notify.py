import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import redact_secrets


RESEND_API_URL = "https://api.resend.com/emails"
RECIPIENT = "kalyadm542@gmail.com"
SUBJECT = "Bienvenido a tu agente diario"
BODY = """Hola,

El agente diario quedó configurado y está listo para ejecutarse.

Recibirás aquí las notificaciones del proyecto.

— Agente diario"""


def send_email(subject: str = SUBJECT, text: str = BODY) -> str:
    api_key = os.environ.get("RESEND_API_KEY")
    sender = os.environ.get("RESEND_FROM_EMAIL")
    if not api_key:
        raise RuntimeError("Falta la variable de entorno RESEND_API_KEY.")
    if not sender:
        raise RuntimeError("Falta la variable de entorno RESEND_FROM_EMAIL.")

    payload = {
        "from": sender,
        "to": [RECIPIENT],
        "subject": subject,
        "text": text,
    }
    request = Request(
        RESEND_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            response_body = response.read()
    except HTTPError as error:
        detail = redact_secrets(error.read().decode("utf-8", errors="replace"))
        raise RuntimeError(f"Resend respondió con HTTP {error.code}: {detail}") from error
    except URLError as error:
        raise RuntimeError(f"No se pudo conectar con Resend: {redact_secrets(str(error.reason))}") from error

    try:
        result = json.loads(response_body)
    except json.JSONDecodeError:
        raise RuntimeError("Resend devolvió una respuesta JSON no válida.") from None

    if not isinstance(result, dict) or not isinstance(result.get("id"), str):
        raise RuntimeError("La respuesta de Resend no contiene un ID de correo válido.")

    return result["id"]


def main() -> int:
    try:
        email_id = send_email()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1

    print(f"Correo enviado correctamente. ID: {email_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
