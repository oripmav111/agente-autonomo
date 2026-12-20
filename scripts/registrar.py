from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from scripts.jarvis_common import assert_not_root, safe_path
from scripts.sanitize import sanitize_value


def registrar(
    agente: str,
    accion: str,
    resultado: str,
    *,
    duracion_ms: int = 0,
    proveedor_usado: str = "",
    detalles: dict | None = None,
    now: datetime | None = None,
) -> Path:
    assert_not_root()
    if not isinstance(duracion_ms, int) or duracion_ms < 0:
        raise ValueError("duracion_ms debe ser un entero no negativo.")
    timestamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    record = sanitize_value(
        {
            "ts": timestamp.isoformat(timespec="seconds"),
            "agente": agente,
            "accion": accion,
            "resultado": resultado,
            "duracion_ms": duracion_ms,
            "proveedor_usado": proveedor_usado,
            "detalles": detalles or {},
        }
    )
    relative = f"logs/{timestamp:%Y%m%d}.jsonl"
    path = safe_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
    return path
