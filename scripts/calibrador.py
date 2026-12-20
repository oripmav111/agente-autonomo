from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.init_db import initialize
from scripts.jarvis_common import append_log, assert_not_root

ALPHA = 1
BETA = 2


def calibrate(decision_id: str, option_id: str, *, successes: int = 0, samples: int = 0, dry_run: bool = False, db_path=None) -> dict:
    assert_not_root()
    if not isinstance(successes, int) or not isinstance(samples, int) or successes < 0 or samples < successes:
        raise ValueError("Aciertos/muestras no válidos.")
    probability = (successes + ALPHA) / (samples + ALPHA + BETA)
    result = {
        "decision_id": decision_id,
        "option_id": option_id,
        "successes": successes,
        "samples": samples,
        "probability": round(probability, 6),
    }
    if dry_run:
        return {"dry_run": True, "writes": False, "calibration": result}
    connection = sqlite3.connect(initialize(db_path), timeout=5)
    try:
        connection.execute(
            "INSERT INTO probabilidades(decision_id,opcion_id,aciertos,muestras,p_estimado) VALUES(?,?,?,?,?)",
            (decision_id, option_id, successes, samples, probability),
        )
        connection.commit()
    finally:
        connection.close()
    append_log(f"Calibración: decisión {decision_id}, opción {option_id}: p={probability:.6f}.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibra probabilidades con resultados observados.")
    parser.add_argument("--decision", default="decision-preview")
    parser.add_argument("--option", default="A")
    parser.add_argument("--successes", type=int, default=0)
    parser.add_argument("--samples", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(calibrate(args.decision, args.option, successes=args.successes, samples=args.samples, dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, TypeError, ValueError, sqlite3.Error) as error:
        print(f"Calibrador: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
