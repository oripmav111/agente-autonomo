from __future__ import annotations

import json
from contextlib import contextmanager
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.init_db import initialize
from scripts.jarvis_common import assert_not_root
from scripts.sanitize import sanitize_text, sanitize_value

MAX_ATTEMPTS = 6
BACKOFF_SECONDS = (60, 300, 1_800, 7_200, 43_200)


def _ts(value: datetime | None = None) -> str:
    return (value or datetime.now(timezone.utc)).isoformat(timespec="seconds")


def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    assert_not_root()
    connection = sqlite3.connect(initialize(db_path), timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=5000")
    return connection


@contextmanager
def _connection(db_path: str | Path | None = None):
    connection = _connect(db_path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def enqueue(
    kind: str,
    payload: dict,
    *,
    now: datetime | None = None,
    db_path: str | Path | None = None,
) -> int:
    if not isinstance(kind, str) or not kind.strip() or len(kind) > 100:
        raise ValueError("tipo de DLQ no válido.")
    if not isinstance(payload, dict):
        raise TypeError("El payload de DLQ debe ser un objeto JSON.")
    safe_payload = sanitize_value(payload)
    current = now or datetime.now(timezone.utc)
    with _connection(db_path) as connection:
        cursor = connection.execute(
            """INSERT INTO dlq
               (creado, actualizado, tipo, payload_json, proximo_intento)
               VALUES (?, ?, ?, ?, ?)""",
            (
                _ts(current),
                _ts(current),
                sanitize_text(kind, max_chars=100),
                json.dumps(safe_payload, ensure_ascii=False, allow_nan=False),
                _ts(current),
            ),
        )
        return int(cursor.lastrowid)


def due_items(*, now: datetime | None = None, limit: int = 50, db_path=None) -> list[dict]:
    if not 1 <= limit <= 500:
        raise ValueError("limit debe estar entre 1 y 500.")
    current = _ts(now)
    with _connection(db_path) as connection:
        rows = connection.execute(
            """SELECT * FROM dlq WHERE estado='PENDIENTE' AND proximo_intento <= ?
               ORDER BY proximo_intento ASC LIMIT ?""",
            (current, limit),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["payload"] = json.loads(item.pop("payload_json"))
        result.append(item)
    return result


def record_failure(
    item_id: int,
    error: str,
    *,
    now: datetime | None = None,
    db_path=None,
) -> dict:
    current = now or datetime.now(timezone.utc)
    with _connection(db_path) as connection:
        row = connection.execute("SELECT intentos FROM dlq WHERE id=?", (item_id,)).fetchone()
        if row is None:
            raise KeyError(f"No existe el elemento DLQ {item_id}.")
        attempts = row["intentos"] + 1
        abandoned = attempts >= MAX_ATTEMPTS
        next_time = current
        if not abandoned:
            next_time += timedelta(seconds=BACKOFF_SECONDS[attempts - 1])
        connection.execute(
            """UPDATE dlq SET intentos=?, actualizado=?, proximo_intento=?, estado=?,
               ultimo_error=? WHERE id=?""",
            (
                attempts,
                _ts(current),
                _ts(next_time),
                "ABANDONADO" if abandoned else "PENDIENTE",
                sanitize_text(error, max_chars=1_000),
                item_id,
            ),
        )
    return {"id": item_id, "attempts": attempts, "status": "ABANDONADO" if abandoned else "PENDIENTE"}


def mark_complete(item_id: int, *, db_path=None) -> None:
    with _connection(db_path) as connection:
        cursor = connection.execute(
            "UPDATE dlq SET estado='COMPLETADO', actualizado=? WHERE id=? AND estado='PENDIENTE'",
            (_ts(), item_id),
        )
        if cursor.rowcount != 1:
            raise KeyError(f"No existe un elemento pendiente DLQ {item_id}.")


def stats(db_path=None) -> dict:
    with _connection(db_path) as connection:
        rows = connection.execute(
            "SELECT estado, COUNT(*) AS total FROM dlq GROUP BY estado"
        ).fetchall()
    return {row["estado"]: row["total"] for row in rows}


if __name__ == "__main__":
    assert_not_root()
    print(stats())
