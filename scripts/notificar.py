from __future__ import annotations

import argparse
import os
import re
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
    read_text,
    redact_secrets,
    safe_path,
    write_json,
)
from scripts.notify import RECIPIENT, send_email

STATE_PATH = "NOTIFICATION_STATE.json"
MAX_BODY_CHARS = 12_000


def _week_id(now: datetime) -> str:
    year, week, _ = now.isocalendar()
    return f"{year}-W{week:02d}"


def _report_body(kind: str, message: str = "", now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    if kind == "emergency":
        return redact_secrets(message.strip())[:MAX_BODY_CHARS]
    log = read_text("LOG.md", "# Registro de actividad\n").splitlines()[-40:]
    tasks = read_text("TAREAS.md", "# Tareas\n").strip()
    pending = read_text("PENDIENTES_SEMANA.md", "# Pendientes de la semana\n").strip()
    opportunities = read_json("OPORTUNIDADES.json", {"opportunities": []})
    ideas = read_json("IDEAS.json", {"ideas": []})
    opportunity_rows = opportunities.get("opportunities", []) if isinstance(opportunities, dict) else []
    idea_rows = ideas.get("ideas", []) if isinstance(ideas, dict) else []
    top_roi = sorted(
        (
            item
            for item in opportunity_rows
            if isinstance(item, dict)
            and isinstance(item.get("roi_estimated_usd_per_hour"), (int, float))
        ),
        key=lambda item: item["roi_estimated_usd_per_hour"],
        reverse=True,
    )[:5]
    roi_lines = [
        f"- {str(item.get('title', 'Oportunidad'))[:160]}: "
        f"{item['roi_estimated_usd_per_hour']:.4f} USD/h (estimado)"
        for item in top_roi
    ] or ["- No hay ROI calculable; faltan estimaciones humanas."]
    draft_paths = sorted(
        path.name
        for path in safe_path("drafts").glob("*.md")
        if path.is_file() and not path.is_symlink()
    )[:20]
    draft_lines = [f"- {name}" for name in draft_paths] or ["- Ningún borrador generado."]
    approvals = sum(
        1
        for item in [*opportunity_rows, *idea_rows]
        if isinstance(item, dict)
        and item.get("status") == "PENDIENTE_APROBACION_HUMANA"
    )
    errors = [
        line[:400]
        for line in log
        if any(marker in line.lower() for marker in ("error", "falló", "fallo", "failed", "bloqueada"))
    ][-10:]
    titles = {
        "daily": f"[JARVIS] Reporte diario — {now.date().isoformat()}",
        "weekly": "[JARVIS] Resumen semanal + pendientes",
    }
    sections = [
        "Hola,",
        "",
        titles[kind],
        f"Destinatario: {RECIPIENT}",
        "",
        f"Estado: {message or 'No hay ingresos verificados; las estimaciones requieren validación humana.'}",
        "",
        "Mejores ROI estimados:",
        *roi_lines,
        "",
        "Borradores locales:",
        *draft_lines,
        "",
        f"Aprobaciones humanas pendientes: {approvals}",
        "",
        "Actividad reciente:",
        "\n".join(log) or "Sin actividad registrada.",
        "",
        "Errores o bloqueos:",
        "\n".join(errors) or "Ninguno registrado.",
        "",
        "Tareas:",
        tasks,
    ]
    if kind == "weekly":
        sections.extend(("", "Pendientes de la semana:", pending, "", f"Semana ISO: {_week_id(now)}"))
    sections.extend(
        (
            "",
            "Los borradores requieren revisión; no se enviaron solicitudes ni se publicó contenido.",
            "— JARVIS",
        )
    )
    return redact_secrets("\n".join(sections))[:MAX_BODY_CHARS]


def send_notification(
    kind: str,
    message: str = "",
    *,
    dry_run: bool = False,
    now: datetime | None = None,
) -> dict:
    if kind not in {"daily", "weekly", "emergency"}:
        raise ValueError("Tipo de notificación no permitido.")
    current_time = now or datetime.now(timezone.utc)
    state = read_json(STATE_PATH, {"daily_sent_on": "", "weekly_sent_iso": "", "emergency_sent_on": ""})
    if not isinstance(state, dict):
        raise RuntimeError("NOTIFICATION_STATE.json tiene una estructura no válida.")
    dedup_key = {
        "daily": ("daily_sent_on", current_time.date().isoformat()),
        "weekly": ("weekly_sent_iso", _week_id(current_time)),
        "emergency": ("emergency_sent_on", current_time.date().isoformat()),
    }[kind]
    if state.get(dedup_key[0]) == dedup_key[1]:
        return {"sent": False, "reason": "Notificación ya enviada en este periodo."}

    subject = {
        "daily": f"[JARVIS] Reporte diario — {current_time.date().isoformat()}",
        "weekly": "[JARVIS] Resumen semanal + pendientes",
        "emergency": f"[JARVIS] 🚨 URGENTE — {re.sub(r'[^A-Za-z0-9 -]', '', message)[:80] or 'fallo crítico'}",
    }[kind]
    body = _report_body(kind, message, current_time)
    if dry_run:
        return {"sent": False, "dry_run": True, "subject": subject, "body": body}

    email_id = send_email(subject, body)
    state[dedup_key[0]] = dedup_key[1]
    state["last_email_id"] = email_id[:100]
    write_json(STATE_PATH, state)
    append_log(f"Notificación {kind} enviada a {RECIPIENT}; ID registrado.")
    return {"sent": True, "subject": subject, "email_id": email_id}


def build_only_report(kind: str) -> Path:
    if kind not in {"daily", "weekly", "emergency"}:
        raise ValueError("Tipo de notificación no permitido.")
    configured = os.environ.get("REPORT_PATH")
    if not configured:
        raise RuntimeError("Falta REPORT_PATH.")
    target = Path(configured)
    if target.is_symlink():
        raise RuntimeError("REPORT_PATH no puede ser un enlace simbólico.")
    runner_temp = Path(os.environ.get("RUNNER_TEMP", "/tmp")).resolve()
    resolved = target.resolve()
    if not resolved.is_relative_to(runner_temp):
        raise RuntimeError("El reporte solo puede escribirse en RUNNER_TEMP.")
    resolved.parent.mkdir(parents=True, exist_ok=True)
    current_time = datetime.now(timezone.utc)
    if kind == "emergency":
        raise ValueError("Los avisos urgentes no se generan en modo build-only.")
    body = _report_body(kind, now=current_time)
    resolved.write_text(f"{body}\n", encoding="utf-8")
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description="Envía reportes limitados mediante Resend.")
    parser.add_argument("--kind", choices=("daily", "weekly", "emergency"), required=True)
    parser.add_argument("--message", default="")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--build-only", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        if args.dry_run and args.build_only:
            parser.error("--dry-run y --build-only no se pueden combinar.")
        if args.build_only:
            result = {"report_path": str(build_only_report(args.kind))}
        else:
            result = send_notification(args.kind, args.message, dry_run=args.dry_run)
    except (OSError, RuntimeError, ValueError) as error:
        safe_message = redact_secrets(str(error))
        append_log(f"Notificación {args.kind} bloqueada: {safe_message}")
        print(safe_message, file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
