import argparse
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.daemon_autonomo import LOG_FILE, redact_secrets
from scripts.notify import send_email


REPORT_PATH_ENV = "REPORT_PATH"
REPORT_MARKER = "- "


def read_project_file(name: str) -> str:
    path = ROOT / name
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f"No se encontró un archivo seguro para el reporte: {name}")
    return redact_secrets(path.read_text(encoding="utf-8").strip())


def recent_log_text(weekly: bool) -> str:
    log_text = read_project_file("LOG.md")
    if not weekly:
        lines = log_text.splitlines()[-40:]
        return "\n".join(lines) or "Sin actividad registrada."

    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    entries: list[list[str]] = []
    current: list[str] | None = None
    for line in log_text.splitlines():
        if line.startswith(REPORT_MARKER) and len(line) > len(REPORT_MARKER) + 10:
            if current is not None:
                entries.append(current)
            timestamp_text = line[2:line.index(": ", 2)]
            try:
                timestamp = datetime.fromisoformat(timestamp_text)
            except ValueError:
                current = None
                continue
            current = [line] if timestamp >= cutoff else None
        elif current is not None:
            current.append(line)
    if current is not None:
        entries.append(current)

    selected = entries[-30:]
    return "\n".join(line for entry in selected for line in entry) or (
        "Sin actividad registrada en los últimos siete días."
    )


def build_report(weekly: bool) -> str:
    now = datetime.now(timezone.utc)
    title = "Resumen semanal" if weekly else "Reporte diario"
    parts = [
        "Hola,",
        "",
        f"{title} del agente autónomo — {now.strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "Actividad registrada:",
        recent_log_text(weekly),
        "",
        "Tareas abiertas:",
        read_project_file("TAREAS.md"),
    ]
    if weekly:
        parts.extend(("", "Pendientes de la semana:", read_project_file("PENDIENTES_SEMANA.md")))
    parts.extend(("", "No se publicaron contenidos ni se automatizaron interacciones sociales."))
    parts.extend(("", "— Agente diario"))
    return redact_secrets("\n".join(parts))[:12_000]


def report_path() -> Path:
    configured = os.environ.get(REPORT_PATH_ENV)
    if not configured:
        raise RuntimeError(f"Falta la variable {REPORT_PATH_ENV}.")
    path = Path(configured)
    if path.is_symlink():
        raise RuntimeError("La ruta del reporte no puede ser un enlace simbólico.")
    base = Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir())).resolve()
    resolved = path.resolve()
    if not resolved.is_relative_to(base):
        raise RuntimeError("El archivo de reporte debe quedar dentro del directorio temporal.")
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera y envía el reporte del agente.")
    parser.add_argument("--weekly", action="store_true", help="Genera un resumen semanal.")
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--build-only",
        action="store_true",
        help="Escribe el reporte en REPORT_PATH sin enviarlo.",
    )
    action.add_argument(
        "--send-existing",
        action="store_true",
        help="Envía el reporte de texto que ya existe en REPORT_PATH.",
    )
    action.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra el reporte sin escribir archivos ni contactar Resend.",
    )
    args = parser.parse_args()

    try:
        if args.send_existing:
            report = report_path().read_text(encoding="utf-8")
        else:
            report = build_report(args.weekly)
        if args.dry_run:
            print(report)
            return 0
        if args.build_only:
            path = report_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(report, encoding="utf-8")
            print("Reporte semanal preparado para el issue.")
            return 0
        subject = (
            "Reporte semanal del agente autónomo"
            if args.weekly
            else "Reporte diario del agente autónomo"
        )
        email_id = send_email(subject, report)
    except (OSError, RuntimeError) as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1

    print(f"Reporte enviado mediante Resend. ID: {email_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
