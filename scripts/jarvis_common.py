from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / "LOG.md"
MAX_JSON_BYTES = 2_000_000
TOKEN_PATTERN = re.compile(
    r"(?i)\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{20,})\b"
)
BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{20,}={0,2}")
PRIVATE_KEY_PATTERN = re.compile(
    r"(?s)-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?"
    r"-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
)


def redact_secrets(text: str) -> str:
    for name in (
        "OPENROUTER_API_KEY",
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "HF_TOKEN",
        "RESEND_API_KEY",
        "STRIPE_SECRET_KEY",
        "STRIPE_WEBHOOK_SECRET",
        "GITHUB_TOKEN",
        "GH_TOKEN",
    ):
        secret = os.environ.get(name)
        if secret:
            text = text.replace(secret, "[REDACTED]")
    text = TOKEN_PATTERN.sub("[REDACTED_TOKEN]", text)
    text = BEARER_PATTERN.sub("Bearer [REDACTED_TOKEN]", text)
    return PRIVATE_KEY_PATTERN.sub("[REDACTED_PRIVATE_KEY]", text)


def assert_not_root() -> None:
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise RuntimeError("JARVIS se niega a ejecutarse como root.")


def safe_path(relative: str | Path) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("La ruta debe ser relativa al repositorio.")
    target = ROOT / path
    resolved = target.resolve(strict=False)
    if not resolved.is_relative_to(ROOT):
        raise ValueError("La ruta sale del repositorio.")
    current = target
    while current != ROOT:
        if current.is_symlink():
            raise RuntimeError(f"No se permiten enlaces simbólicos: {current.relative_to(ROOT)}")
        current = current.parent
    return target


def read_text(relative: str | Path, default: str | None = None) -> str:
    path = safe_path(relative)
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(f"No existe {path.relative_to(ROOT)}.")
    if not path.is_file():
        raise RuntimeError(f"No es un archivo regular: {path.relative_to(ROOT)}.")
    return path.read_text(encoding="utf-8")


def write_text(relative: str | Path, text: str) -> Path:
    path = safe_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise RuntimeError(f"No se permite escribir en un enlace: {path.relative_to(ROOT)}.")
    path.write_text(redact_secrets(text), encoding="utf-8")
    return path


def read_json(relative: str | Path, default):
    path = safe_path(relative)
    if not path.exists():
        return default
    if not path.is_file() or path.stat().st_size > MAX_JSON_BYTES:
        raise RuntimeError(f"JSON no válido o demasiado grande: {path.relative_to(ROOT)}.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RuntimeError(f"JSON inválido en {path.relative_to(ROOT)}.") from error


def write_json(relative: str | Path, value) -> Path:
    path = safe_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise RuntimeError(f"No se permite escribir en un enlace: {path.relative_to(ROOT)}.")
    serialized = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if len(serialized.encode("utf-8")) > MAX_JSON_BYTES:
        raise RuntimeError(f"JSON demasiado grande: {path.relative_to(ROOT)}.")
    fd, temporary_name = tempfile.mkstemp(prefix=".jarvis-", dir=path.parent, text=True)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(redact_secrets(serialized))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
    return path


def append_log(message: str) -> None:
    current = read_text("LOG.md", "# Registro de actividad\n")
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry = f"\n- {timestamp}: {redact_secrets(message).strip()}\n"
    write_text("LOG.md", (current.rstrip() + entry)[-200_000:])
