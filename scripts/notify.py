import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RESEND_API_URL = "https://api.resend.com/emails"
RECIPIENT = "kalyadm542@gmail.com"
SUBJECT = "Bienvenido a tu agente diario"
BODY = """Hola,

El agente diario quedó configurado y está listo para ejecutarse.

Recibirás aquí las notificaciones del proyecto.

— Agente diario"""


def main() -> int:
    api_key = os.environ.get("RESEND_API_KEY")
    sender = os.environ.get("RESEND_FROM_EMAIL")
    if not api_key:
        print("Falta la variable de entorno RESEND_API_KEY.", file=sys.stderr)
        return 1
    if not sender:
        print("Falta la variable de entorno RESEND_FROM_EMAIL.", file=sys.stderr)
        return 1

    payload = {
        "from": sender,
        "to": [RECIPIENT],
        "subject": SUBJECT,
        "text": BODY,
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
        detail = error.read().decode("utf-8", errors="replace")
        print(f"Resend respondió con HTTP {error.code}: {detail}", file=sys.stderr)
        return 1
    except URLError as error:
        print(f"No se pudo conectar con Resend: {error.reason}", file=sys.stderr)
        return 1

    try:
        result = json.loads(response_body)
    except json.JSONDecodeError:
        print("Resend devolvió una respuesta JSON no válida.", file=sys.stderr)
        return 1

    if not isinstance(result, dict) or not isinstance(result.get("id"), str):
        print("La respuesta de Resend no contiene un ID de correo válido.", file=sys.stderr)
        return 1

    print(f"Correo enviado correctamente. ID: {result['id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
