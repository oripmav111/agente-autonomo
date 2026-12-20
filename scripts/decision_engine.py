from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.init_db import initialize
from scripts.jarvis_common import append_log, assert_not_root
from scripts.sanitize import sanitize_text


def create_decision(question: str, options: list[dict], *, dry_run: bool = False, db_path=None) -> dict:
    assert_not_root()
    question = sanitize_text(question, max_chars=1_000)
    if not question or not 2 <= len(options) <= 4:
        raise ValueError("Se requieren una pregunta y entre 2 y 4 opciones.")
    normalized = []
    for option in options:
        if not isinstance(option, dict) or not isinstance(option.get("id"), str):
            raise ValueError("Cada opción debe ser un objeto con id.")
        normalized.append({
            "id": sanitize_text(option["id"], max_chars=50),
            "cost_usd": float(option.get("cost_usd", 0)),
            "time_hours": float(option.get("time_hours", 0)),
            "ev_7d": float(option.get("ev_7d", 0)),
            "ev_90d": float(option.get("ev_90d", 0)),
            "risk": sanitize_text(str(option.get("risk", "unknown")), max_chars=100),
        })
    digest = hashlib.sha256(question.encode("utf-8")).hexdigest()[:16]
    decision_id = f"decision-{digest}"
    result = {"id": decision_id, "question": question, "options": normalized, "status": "PENDIENTE"}
    if dry_run:
        return {"dry_run": True, "writes": False, "decision": result}
    connection = sqlite3.connect(initialize(db_path), timeout=5)
    try:
        connection.execute(
            "INSERT OR REPLACE INTO decisiones(id,ts,pregunta,opciones_json,estado) VALUES(?,?,?,?,?)",
            (decision_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), question, json.dumps(normalized), "PENDIENTE"),
        )
        connection.commit()
    finally:
        connection.close()
    append_log(f"Decisión: {decision_id} creada; requiere elección humana.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea una decisión EV sin elegir ni gastar.")
    parser.add_argument("--question", default="¿Qué opción priorizar?")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        options = [
            {"id": "A", "cost_usd": 0, "time_hours": 2, "ev_7d": 0, "ev_90d": 0, "risk": "BAJO"},
            {"id": "B", "cost_usd": 0, "time_hours": 4, "ev_7d": 0, "ev_90d": 0, "risk": "MEDIO"},
        ]
        print(create_decision(args.question, options, dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, TypeError, ValueError, sqlite3.Error) as error:
        print(f"Decisión: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
