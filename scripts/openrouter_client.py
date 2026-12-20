import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "prime-intellect/intellect-4:free"


def redact_secrets(text: str) -> str:
    for name in ("OPENROUTER_API_KEY", "RESEND_API_KEY", "GITHUB_TOKEN", "GH_TOKEN"):
        secret = os.environ.get(name)
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return text


def complete(messages: list[dict[str, str]], max_tokens: int = 2000) -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("Falta OPENROUTER_API_KEY.")

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0,
    }
    request = Request(
        OPENROUTER_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            response_body = response.read(1_000_001)
    except HTTPError as error:
        detail = redact_secrets(error.read(2_000).decode("utf-8", errors="replace"))
        raise RuntimeError(f"OpenRouter respondió con HTTP {error.code}: {detail}") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"No se pudo completar la solicitud a OpenRouter: {error}") from error

    if len(response_body) > 1_000_000:
        raise RuntimeError("La respuesta de OpenRouter supera el límite permitido.")
    try:
        result = json.loads(response_body)
        content = result["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
        raise RuntimeError("OpenRouter devolvió una respuesta sin contenido válido.") from error
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("OpenRouter devolvió contenido vacío o no textual.")
    return redact_secrets(content.strip())
