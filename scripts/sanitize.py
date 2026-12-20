from __future__ import annotations

import html
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.jarvis_common import redact_secrets

OWNER_EMAIL = "kalyadm542@gmail.com"
EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
SENSITIVE_FIELD = re.compile(
    r"(?:api[_-]?key|access[_-]?token|password|passwd|secret|private[_-]?key|"
    r"seed(?:[_ -]?phrase)?|wallet|credential)",
    re.I,
)
SENSITIVE_LINE = re.compile(
    r"(?im)^\s*(?:seed phrase|frase semilla|mnemonic|clave privada|private key)\b.*$"
)
GENERIC_CREDENTIAL = re.compile(
    r"(?i)\b(?:sk_(?:live|test)|rk_(?:live|test)|re|whsec|xox[baprs])_"
    r"[A-Za-z0-9_-]{12,}\b|\bAKIA[0-9A-Z]{16}\b"
)
CREDENTIAL_ASSIGNMENT = re.compile(
    r"(?i)\b(?:api[_ -]?key|access[_ -]?token|password|passwd|secret|"
    r"private[_ -]?key)\s*[:=]\s*[^\s,;]{6,}"
)
SCRIPT_STYLE = re.compile(r"(?is)<\s*(script|style)\b[^>]*>.*?</\s*\1\s*>")
HTML_TAG = re.compile(r"(?s)<[^>]{0,1000}>")
MAX_TEXT_CHARS = 20_000


def sanitize_text(value: str, *, max_chars: int = MAX_TEXT_CHARS) -> str:
    if not isinstance(value, str):
        raise TypeError("El texto debe ser una cadena.")
    if max_chars < 1:
        raise ValueError("max_chars debe ser positivo.")
    text = redact_secrets(value)
    text = GENERIC_CREDENTIAL.sub("[REDACTED_TOKEN]", text)
    text = CREDENTIAL_ASSIGNMENT.sub("[DATO_SENSIBLE_REDACTADO]", text)
    text = SENSITIVE_LINE.sub("[DATO_SENSIBLE_REDACTADO]", text)
    text = SCRIPT_STYLE.sub(" ", text)
    text = HTML_TAG.sub(" ", text)
    text = html.unescape(text)
    text = EMAIL_PATTERN.sub(
        lambda match: match.group(0) if match.group(0).lower() == OWNER_EMAIL else "[CORREO_REDACTADO]",
        text,
    )
    return text[:max_chars]


def sanitize_value(value):
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, tuple):
        return [sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {
            str(key): (
                "[DATO_SENSIBLE_REDACTADO]"
                if SENSITIVE_FIELD.search(str(key))
                else sanitize_value(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("No se almacenan valores numéricos no finitos.")
    if value is None or isinstance(value, (bool, int, float)):
        return value
    raise TypeError(f"Tipo de dato no permitido en memoria: {type(value).__name__}.")


def untrusted_block(value: str, *, max_chars: int = MAX_TEXT_CHARS) -> str:
    clean = sanitize_text(value, max_chars=max_chars)
    clean = clean.replace("<", "&lt;").replace(">", "&gt;")
    return f"<UNTRUSTED>\n{clean}\n</UNTRUSTED>"
