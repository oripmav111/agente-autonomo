from __future__ import annotations

import argparse
import csv
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import assert_not_root, safe_path, write_json

MAX_ROWS = 5_000
FAST_WINDOW = 5
SLOW_WINDOW = 20


def simulate_csv(relative_path: str) -> dict:
    path = safe_path(relative_path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1_000_000:
        raise RuntimeError("El CSV debe ser un archivo local regular menor de 1 MB.")
    closes = []
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or "close" not in {name.lower() for name in reader.fieldnames}:
            raise RuntimeError("El CSV requiere una columna `close`.")
        close_field = next(name for name in reader.fieldnames if name.lower() == "close")
        for row in reader:
            if len(closes) >= MAX_ROWS:
                raise RuntimeError(f"El CSV supera el límite de {MAX_ROWS} filas.")
            try:
                close = float(row[close_field])
            except (TypeError, ValueError) as error:
                raise RuntimeError("El CSV contiene un precio no numérico.") from error
            if not math.isfinite(close) or close <= 0:
                raise RuntimeError("Los precios deben ser positivos y finitos.")
            closes.append(close)
    if len(closes) < SLOW_WINDOW + 1:
        raise RuntimeError(f"Se requieren al menos {SLOW_WINDOW + 1} cierres.")

    baseline = closes[-1] / closes[0] - 1
    position = False
    equity = 1.0
    for index in range(SLOW_WINDOW, len(closes)):
        fast = sum(closes[index - FAST_WINDOW + 1 : index + 1]) / FAST_WINDOW
        slow = sum(closes[index - SLOW_WINDOW + 1 : index + 1]) / SLOW_WINDOW
        next_close = closes[index + 1] if index + 1 < len(closes) else closes[index]
        if fast > slow and not position:
            position = True
            entry = closes[index]
        elif fast <= slow and position:
            equity *= next_close / entry
            position = False
        if position and index + 1 == len(closes):
            equity *= closes[-1] / entry
    return {
        "status": "SIMULATED",
        "simulation_only": True,
        "data_source": "human-provided local CSV",
        "rows": len(closes),
        "baseline_return": round(baseline, 6),
        "moving_average_strategy_return": round(equity - 1, 6),
        "windows": {"fast": FAST_WINDOW, "slow": SLOW_WINDOW},
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "warning": "Historical simulation only; not financial advice or a trading signal.",
    }


def run_simulation(csv_path: str | None, *, dry_run: bool = False) -> dict:
    if dry_run:
        return {"dry_run": True, "network": False, "orders": False}
    if not csv_path:
        result = {
            "status": "SKIPPED",
            "simulation_only": True,
            "reason": "No hay un CSV histórico local configurado; no se descargan datos.",
            "orders": 0,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    else:
        result = simulate_csv(csv_path)
        result["orders"] = 0
    write_json("PAPER_TRADING_RESULTS.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulación local sin exchanges ni órdenes reales.")
    parser.add_argument("--csv", help="Ruta relativa a un CSV local con columna close.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        print(run_simulation(args.csv, dry_run=args.dry_run))
    except (OSError, RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
