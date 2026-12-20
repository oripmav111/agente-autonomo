from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.jarvis_common import assert_not_root
from scripts.init_db import initialize
from scripts.sanitize import sanitize_text, sanitize_value


def record(
    component: str,
    *,
    status: str = "OK",
    details: dict | None = None,
    now: datetime | None = None,
    db_path=None,
) -> None:
    assert_not_root()
    if status not in {"OK", "DEGRADED", "ERROR"}:
        raise ValueError("Estado de heartbeat no permitido.")
    if not isinstance(component, str) or not component.strip() or len(component) > 100:
        raise ValueError("Componente no válido.")
    timestamp = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
    safe_details = sanitize_value(details or {})
    with _connection(db_path) as connection:
        connection.execute(
            """INSERT INTO heartbeats(componente, ts, estado, detalles_json)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(componente) DO UPDATE SET ts=excluded.ts,
               estado=excluded.estado, detalles_json=excluded.detalles_json""",
            (
                sanitize_text(component, max_chars=100),
                timestamp,
                status,
                json.dumps(safe_details, ensure_ascii=False, allow_nan=False),
            ),
        )


@contextmanager
def _connection(db_path=None):
    connection = sqlite3.connect(initialize(db_path), timeout=5)
    try:
        connection.execute("PRAGMA busy_timeout=5000")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def status(
    *,
    now: datetime | None = None,
    warning_after: timedelta = timedelta(hours=12),
    critical_after: timedelta = timedelta(hours=24),
    db_path=None,
) -> list[dict]:
    if warning_after.total_seconds() <= 0 or critical_after <= warning_after:
        raise ValueError("Los umbrales de heartbeat no son válidos.")
    current = now or datetime.now(timezone.utc)
    with _connection(db_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("SELECT * FROM heartbeats ORDER BY componente").fetchall()
    results = []
    for row in rows:
        heartbeat = datetime.fromisoformat(row["ts"])
        age = current - heartbeat
        state = (
            "CRITICAL"
            if age >= critical_after
            else "STALE"
            if age >= warning_after
            else row["estado"]
        )
        results.append(
            {
                "component": row["componente"],
                "last_seen": row["ts"],
                "age_seconds": max(0, int(age.total_seconds())),
                "status": state,
                "details": json.loads(row["detalles_json"]),
            }
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Registra o consulta heartbeats sin auto-reparación.")
    parser.add_argument("command", choices=("record", "status"))
    parser.add_argument("--component", default="cloud")
    parser.add_argument("--state", choices=("OK", "DEGRADED", "ERROR"), default="OK")
    args = parser.parse_args()
    assert_not_root()
    if args.command == "record":
        record(args.component, status=args.state)
        print({"recorded": args.component, "status": args.state})
    else:
        print(status())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
