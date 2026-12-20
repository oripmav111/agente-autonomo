from __future__ import annotations

import argparse
import html
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import (
    assert_not_root,
    read_json,
    read_text,
    safe_path,
    write_text,
)

MAX_OPPORTUNITIES = 20
MAX_DRAFTS = 50


def _read_optional_json(relative: str, default: dict) -> dict:
    try:
        value = read_json(relative, default)
    except StopIteration:
        return default
    return value if isinstance(value, dict) else default


def _text(value, limit: int = 300) -> str:
    if not isinstance(value, str):
        return ""
    return html.escape(value[:limit], quote=True)


def _safe_url(value) -> str:
    if not isinstance(value, str) or not value.startswith("https://") or len(value) > 2_000:
        return ""
    return html.escape(value, quote=True)


def render_dashboard() -> str:
    opportunities_data = _read_optional_json("OPORTUNIDADES.json", {"opportunities": []})
    if not isinstance(opportunities_data, dict):
        opportunities_data = {"opportunities": []}
    opportunities = opportunities_data.get("opportunities", [])
    if not isinstance(opportunities, list):
        opportunities = []
    top = sorted(
        (
            item
            for item in opportunities
            if isinstance(item, dict)
            and isinstance(item.get("roi_estimated_usd_per_hour"), (int, float))
        ),
        key=lambda item: item["roi_estimated_usd_per_hour"],
        reverse=True,
    )[:MAX_OPPORTUNITIES]

    memory = read_text_if_present("MEMORIA_ESTRATEGICA.md")
    strategy_lines = [
        line.strip()
        for line in memory.splitlines()
        if line.startswith("- `") and len(line) < 500
    ]
    drafts = sorted(
        path.name
        for path in (safe_path("drafts")).glob("*.md")
        if path.is_file() and not path.is_symlink()
    )[:MAX_DRAFTS]
    paper = _read_optional_json("PAPER_TRADING_RESULTS.json", {"status": "No hay simulación"})
    paper_status = _text(str(paper.get("status", "No hay datos")) if isinstance(paper, dict) else "No hay datos")
    objective = read_text_if_present("OBJETIVO.md")
    goal = _text(next((line.split(":", 1)[1].strip() for line in objective.splitlines() if line.startswith("- Meta:")), "No configurada"))
    income_state = "Sin ingresos verificados; requiere confirmación humana."
    income = _read_optional_json("INGRESOS.json", {"verified_usd": 0.0, "entries": 0})
    verified_income = (
        f"{float(income.get('verified_usd', 0.0)):.2f} USD verificados"
        if isinstance(income, dict)
        else "Sin ingresos verificados"
    )
    activation = _read_optional_json("INCOME_ACTIVATION.json", {"status": "BLOQUEADO_APROBACION_HUMANA"})
    activation_state = _text(
        activation.get("status", "BLOQUEADO_APROBACION_HUMANA")
        if isinstance(activation, dict)
        else "BLOQUEADO_APROBACION_HUMANA"
    )

    opportunity_rows = []
    for item in top:
        title = _text(item.get("title", "Sin título"))
        url = _safe_url(item.get("url"))
        link = f'<a href="{url}" rel="noopener noreferrer">{title}</a>' if url else title
        roi = html.escape(f"{item['roi_estimated_usd_per_hour']:.4f}")
        opportunity_rows.append(f"<li>{link} — ROI estimado: {roi} USD/h</li>")
    opportunity_html = "\n".join(opportunity_rows) or "<li>Sin oportunidades con ROI calculable.</li>"
    strategies_html = "\n".join(f"<li>{_text(line, 500)}</li>" for line in strategy_lines) or "<li>Sin estrategias registradas.</li>"
    drafts_html = "\n".join(f"<li>{_text(name, 200)}</li>" for name in drafts) or "<li>Sin borradores listos.</li>"
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="referrer" content="no-referrer">
  <title>JARVIS — panel</title>
  <style>
    :root {{ color-scheme: dark; font-family: system-ui, sans-serif; background: #101820; color: #eef4f7; }}
    body {{ max-width: 960px; margin: 0 auto; padding: 1.5rem; }}
    h1, h2 {{ color: #8fe3c0; }}
    section {{ background: #1b2933; border: 1px solid #40525e; border-radius: .7rem; margin: 1rem 0; padding: 1rem; }}
    a {{ color: #a9d8ff; overflow-wrap: anywhere; }}
    li {{ margin: .55rem 0; overflow-wrap: anywhere; }}
    small {{ color: #b7c5ce; }}
  </style>
</head>
<body>
  <h1>JARVIS — panel de revisión</h1>
  <p><small>Actualizado: {generated}. Los ROI son estimaciones, no ingresos.</small></p>
  <section><h2>Meta</h2><p>{goal}</p><p>{income_state}</p></section>
  <section><h2>Ingresos y cobro</h2><p>{verified_income}. Estado de cobro: {activation_state}. No se ejecutan pagos.</p></section>
  <section><h2>Oportunidades puntuadas</h2><ul>{opportunity_html}</ul></section>
  <section><h2>Estrategias</h2><ul>{strategies_html}</ul></section>
  <section><h2>Borradores listos</h2><p>Solo para revisión humana; no se publican ni envían.</p><ul>{drafts_html}</ul></section>
  <section><h2>Paper trading</h2><p>{paper_status}. Solo simulación; cero órdenes reales.</p></section>
</body>
</html>
"""


def read_text_if_present(relative: str) -> str:
    return read_text(relative, "")


def update_dashboard(*, dry_run: bool = False) -> dict:
    content = render_dashboard()
    if dry_run:
        return {"dry_run": True, "bytes": len(content.encode("utf-8"))}
    write_text("dashboard/index.html", content)
    return {"updated": "dashboard/index.html", "bytes": len(content.encode("utf-8"))}


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera HTML estático escapando datos externos.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        print(update_dashboard(dry_run=args.dry_run))
    except (OSError, RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
