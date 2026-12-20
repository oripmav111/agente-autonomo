from __future__ import annotations

import argparse
import copy
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import (
    append_log,
    assert_not_root,
    read_json,
    write_json,
    write_text,
)

DEFAULT_STATE = {
    "deprecation_threshold_cycles": 42,
    "active_strategy_id": "remote-software-work",
    "strategies": [
        {
            "id": "remote-software-work",
            "status": "ACTIVA",
            "cycles_without_traction": 0,
            "traction_count": 0,
        },
        {
            "id": "digital-product-ideas",
            "status": "INACTIVA",
            "cycles_without_traction": 0,
            "traction_count": 0,
        },
    ],
}
STRATEGY_IDS = {"remote-software-work", "digital-product-ideas"}
SCORE_FIELDS = (
    "payout_potential_usd",
    "success_probability",
    "effort_hours",
    "risk_factor",
)


def _valid_number(value, *, minimum: float, maximum: float) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and minimum <= value <= maximum
    )


def score_opportunities(*, dry_run: bool = False) -> dict:
    data = read_json("OPORTUNIDADES.json", {"opportunities": []})
    if not isinstance(data, dict) or not isinstance(data.get("opportunities"), list):
        raise RuntimeError("OPORTUNIDADES.json debe contener una lista opportunities.")

    scored = []
    for item in data["opportunities"]:
        if not isinstance(item, dict):
            continue
        strategy_id = item.get("strategy")
        if strategy_id not in STRATEGY_IDS:
            strategy_id = (
                "digital-product-ideas"
                if item.get("kind") == "trend"
                else "remote-software-work"
            )
        item["strategy"] = strategy_id
        values = [item.get(field) for field in SCORE_FIELDS]
        if not all(
            _valid_number(value, minimum=lower, maximum=upper)
            for value, lower, upper in zip(values, (0.01, 0, 0.1, 1), (100_000_000, 1, 10_000, 100))
        ):
            item["roi_estimated_usd_per_hour"] = None
            item["status"] = "PENDIENTE_ESTIMACION_HUMANA"
            continue

        payout, probability, hours, risk = values
        roi = (payout * probability) / (hours * risk)
        item["roi_estimated_usd_per_hour"] = round(roi, 6)
        item["status"] = "PENDIENTE_APROBACION_HUMANA"
        scored.append(item)

    best = max(
        scored,
        key=lambda item: (item["roi_estimated_usd_per_hour"], item.get("title", "")),
        default=None,
    )
    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scored_count": len(scored),
        "unscored_count": len(data["opportunities"]) - len(scored),
        "best_opportunity_id": best.get("id") if best else None,
        "best_roi_estimated_usd_per_hour": (
            best["roi_estimated_usd_per_hour"] if best else None
        ),
    }

    state = read_json("STRATEGY_STATE.json", copy.deepcopy(DEFAULT_STATE))
    if not isinstance(state, dict) or not isinstance(state.get("strategies"), list):
        raise RuntimeError("STRATEGY_STATE.json tiene una estructura no válida.")
    threshold = state.get("deprecation_threshold_cycles", 42)
    if not isinstance(threshold, int) or not 1 <= threshold <= 10_000:
        raise RuntimeError("El umbral de ciclos de estrategia no es válido.")
    strategies = {}
    for strategy in state["strategies"]:
        if (
            not isinstance(strategy, dict)
            or strategy.get("id") not in STRATEGY_IDS
            or strategy.get("id") in strategies
            or strategy.get("status") not in {"ACTIVA", "INACTIVA", "DEPRECATED"}
        ):
            raise RuntimeError("La lista de estrategias contiene datos no válidos.")
        strategies[strategy["id"]] = strategy
    for strategy_id in STRATEGY_IDS:
        strategies.setdefault(
            strategy_id,
            {
                "id": strategy_id,
                "status": "INACTIVA",
                "cycles_without_traction": 0,
                "traction_count": 0,
            },
        )
    state["strategies"] = list(strategies.values())
    active_id = state.get("active_strategy_id")
    if active_id not in strategies or strategies[active_id].get("status") == "DEPRECATED":
        active_id = next(
            (
                strategy_id
                for strategy_id, strategy in strategies.items()
                if strategy.get("status") == "ACTIVA"
            ),
            "remote-software-work",
        )
    for strategy_id, strategy in strategies.items():
        if strategy_id != active_id and strategy.get("status") == "ACTIVA":
            strategy["status"] = "INACTIVA"
    strategies[active_id]["status"] = "ACTIVA"
    active = strategies[active_id]
    traction = active.get("traction_count", 0)
    cycles = active.get("cycles_without_traction", 0)
    previous_traction = active.get("last_traction_count", 0)
    if (
        not isinstance(traction, int)
        or not isinstance(cycles, int)
        or not isinstance(previous_traction, int)
        or min(traction, cycles, previous_traction) < 0
    ):
        raise RuntimeError("Las métricas de estrategia deben ser enteros.")
    if traction > previous_traction:
        active["cycles_without_traction"] = 0
        active["last_traction_count"] = traction
    else:
        active["cycles_without_traction"] = cycles + 1
    pivoted_from = None
    if active["cycles_without_traction"] >= threshold:
        active["status"] = "DEPRECATED"
        active["deprecated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        alternatives = [
            item
            for item in scored
            if item.get("strategy") != active_id
            and strategies[item["strategy"]].get("status") != "DEPRECATED"
        ]
        next_id = (
            max(
                alternatives,
                key=lambda item: (
                    item["roi_estimated_usd_per_hour"],
                    item.get("title", ""),
                ),
            )["strategy"]
            if alternatives
            else next(
                (strategy_id for strategy_id in STRATEGY_IDS if strategy_id != active_id),
                "remote-software-work",
            )
        )
        strategies[next_id]["status"] = "ACTIVA"
        state["active_strategy_id"] = next_id
        pivoted_from = active_id
    else:
        state["active_strategy_id"] = active_id

    if not dry_run:
        write_json("OPORTUNIDADES.json", data)
        write_json("STRATEGY_STATE.json", state)
        lines = [
            "# Memoria estratégica",
            "",
            "Puntuación ROI = pago potencial × probabilidad / (horas × factor de riesgo).",
            "Los valores son estimaciones manuales; no equivalen a ingresos realizados.",
            "",
        ]
        for strategy in state["strategies"]:
            lines.append(
                f"- `{strategy.get('id', 'unknown')}`: **{strategy.get('status', 'ACTIVA')}**; "
                f"ciclos sin tracción: {strategy.get('cycles_without_traction', 0)}; "
                f"tracción registrada: {strategy.get('traction_count', 0)}."
            )
        write_text("MEMORIA_ESTRATEGICA.md", "\n".join(lines) + "\n")
        append_log(
            f"Scoring: {len(scored)} oportunidad(es) puntuadas; "
            f"{result['unscored_count']} requieren estimaciones humanas."
            + (
                f" Estrategia {pivoted_from} deprecada; pivot a {state['active_strategy_id']}."
                if pivoted_from
                else ""
            )
        )
    result["active_strategy_id"] = state["active_strategy_id"]
    result["pivoted_from"] = pivoted_from
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Calcula ROI con estimaciones explícitas.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        print(score_opportunities(dry_run=args.dry_run))
    except (OSError, RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
