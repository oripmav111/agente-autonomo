from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = Path(__file__).with_name("jarvis_schema.sql")


def initialize(path: str | Path | None = None) -> Path:
    target = Path(path) if path else ROOT / "data" / "jarvis.db"
    if not target.is_absolute():
        target = ROOT / target
    for candidate in (target, *target.parents):
        if candidate.is_symlink():
            raise ValueError(f"No se inicializa SQLite a través de un enlace: {candidate}")
    if target.exists() and not target.is_file():
        raise ValueError("La ruta SQLite no es un archivo regular.")
    if any(Path(f"{target}{suffix}").is_symlink() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Los archivos auxiliares de SQLite no pueden ser enlaces.")
    target.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        connection.executescript(SCHEMA.read_text(encoding="utf-8"))
        connection.commit()
    finally:
        connection.close()
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Inicializa el SQLite de negocio local.")
    parser.add_argument("--db", help="Ruta opcional para pruebas; por defecto data/jarvis.db.")
    args = parser.parse_args()
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        print("El inicializador se niega a ejecutarse como root.", file=sys.stderr)
        return 1
    try:
        path = initialize(args.db)
    except (OSError, sqlite3.Error) as error:
        print(f"No se pudo inicializar la base de Jarvis: {error}", file=sys.stderr)
        return 1
    print(f"Base inicializada: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
