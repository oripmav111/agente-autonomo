from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts import (
    ab_tester,
    brain,
    conversion_tracker,
    decision_engine,
    dlq,
    builder_agent,
    dashboard_agent,
    foros_scanner,
    ideas_intake,
    income_activator,
    ingresos,
    income_scout,
    heartbeat,
    lead_hunter,
    memoria_resumen,
    model_router,
    notificar,
    paper_trading_agent,
    product_packager,
    seo_traffic_engine,
    strategy_scorer,
    stripe_integration,
    traffic_distributor,
    treasury_agent,
)
from scripts.jarvis_common import (
    ROOT,
    append_log,
    assert_not_root,
    read_text,
    redact_secrets,
    safe_path,
    write_text,
)

STATE_BRANCH = "jarvis/state"
STATE_FILES = (
    "BUILDER_STATE.json",
    "IDEAS.json",
    "LOG.md",
    "MEMORIA_ESTRATEGICA.md",
    "MODEL_ROUTER_STATE.json",
    "NOTIFICATION_STATE.json",
    "OPORTUNIDADES.json",
    "PAPER_TRADING_RESULTS.json",
    "PENDIENTES_SEMANA.md",
    "FOROS.json",
    "MEMORIA_RESUMIDA.md",
    "MEMORIA_CONVERSACION.md",
    "TRAFFIC_DRAFTS.json",
    "AB_VARIANTS.json",
    "INCOME_ACTIVATION.json",
    "TREASURY_PLAN.json",
    "CONVERSION_EVENTS.json",
    "OFERTAS_COBRO.json",
    "STRATEGY_STATE.json",
    "TAREAS.md",
)
STATE_DIRS = ("dashboard", "drafts")
MAX_STATE_FILE_BYTES = 1_000_000
TASK_PATTERN = re.compile(r"(?m)^- \[( |x)\] ([a-z0-9-]+)$")


def _git(arguments: list[str], cwd: Path = ROOT, *, timeout: int = 30) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    for name in (
        "OPENROUTER_API_KEY",
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "HF_TOKEN",
        "RESEND_API_KEY",
        "GITHUB_TOKEN",
        "GH_TOKEN",
    ):
        environment.pop(name, None)
    return subprocess.run(
        ["git", *arguments],
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _state_allowed(relative: str) -> bool:
    if relative in STATE_FILES or relative == "dashboard/index.html":
        return True
    return relative.startswith("drafts/") and relative.endswith(".md") and "/" not in relative[7:]


def _merge_tasks(main_text: str, stored_text: str) -> str:
    stored_status = {
        task_id: status
        for status, task_id in TASK_PATTERN.findall(stored_text)
    }
    main_ids = set()
    merged_lines = []
    for line in main_text.splitlines():
        match = TASK_PATTERN.fullmatch(line)
        if match:
            status, task_id = match.groups()
            main_ids.add(task_id)
            status = stored_status.get(task_id, status)
            line = f"- [{status}] {task_id}"
        merged_lines.append(line)
    for status, task_id in TASK_PATTERN.findall(stored_text):
        if task_id not in main_ids and task_id == "review-ideas":
            merged_lines.append(f"- [{status}] {task_id}")
    return "\n".join(merged_lines).rstrip() + "\n"


def restore_state() -> dict:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return {"restored": False, "reason": "Fuera de GitHub Actions."}
    main_tasks = read_text("TAREAS.md", "# Tareas\n")
    remote = _git(["ls-remote", "--heads", "origin", f"refs/heads/{STATE_BRANCH}"])
    if remote.returncode:
        raise RuntimeError(f"No se pudo consultar la rama de estado: {remote.stderr.strip()[:300]}")
    if not remote.stdout.strip():
        return {"restored": False, "reason": "La rama de estado aún no existe."}

    ref = f"refs/remotes/origin/{STATE_BRANCH}"
    fetched = _git(["fetch", "--no-tags", "origin", f"refs/heads/{STATE_BRANCH}:{ref}"])
    if fetched.returncode:
        raise RuntimeError(f"No se pudo descargar el estado: {fetched.stderr.strip()[:300]}")
    listing = _git(["ls-tree", "-r", ref])
    if listing.returncode:
        raise RuntimeError(f"No se pudo leer el árbol de estado: {listing.stderr.strip()[:300]}")

    restored = []
    for line in listing.stdout.splitlines():
        if "\t" not in line:
            continue
        metadata, relative = line.split("\t", 1)
        mode, object_type, _object_id = metadata.split()
        if not _state_allowed(relative):
            continue
        if mode != "100644" or object_type != "blob":
            raise RuntimeError(f"Se rechazó un archivo de estado no regular: {relative}")
        result = _git(["show", f"{ref}:{relative}"])
        if result.returncode:
            raise RuntimeError(f"No se pudo restaurar {relative}: {result.stderr.strip()[:200]}")
        content = result.stdout
        if len(content.encode("utf-8")) > MAX_STATE_FILE_BYTES:
            raise RuntimeError(f"El archivo persistente es demasiado grande: {relative}")
        if relative == "TAREAS.md":
            content = _merge_tasks(main_tasks, content)
        write_text(relative, content)
        restored.append(relative)
    return {"restored": True, "files": len(restored)}


def _collect_state(destination: Path) -> list[str]:
    copied = []
    candidates = []
    for relative in STATE_FILES:
        path = safe_path(relative)
        if path.exists():
            candidates.append((path, relative))
    for directory in STATE_DIRS:
        root = safe_path(directory)
        if root.exists():
            if root.is_symlink() or not root.is_dir():
                raise RuntimeError(f"Ruta de estado inválida: {directory}")
            for path in root.rglob("*"):
                if path.is_symlink():
                    raise RuntimeError(f"No se persisten enlaces simbólicos: {path.relative_to(ROOT)}")
                relative = path.relative_to(ROOT).as_posix()
                if path.is_file() and path.suffix in {".md", ".html"} and _state_allowed(relative):
                    candidates.append((path, relative))

    total_bytes = 0
    for source, relative in candidates:
        if source.is_symlink() or not source.is_file():
            raise RuntimeError(f"No se persiste un archivo no regular: {relative}")
        size = source.stat().st_size
        total_bytes += size
        if size > MAX_STATE_FILE_BYTES or total_bytes > 10_000_000:
            raise RuntimeError("El conjunto de datos para persistir supera el límite.")
        target = destination / relative
        destination_root = destination.resolve()
        if target.is_symlink() or not target.resolve(strict=False).is_relative_to(destination_root):
            raise RuntimeError(f"Destino de estado no seguro: {relative}")
        parent = target.parent
        while parent != destination:
            if parent.is_symlink():
                raise RuntimeError(f"Directorio de estado no seguro: {relative}")
            parent = parent.parent
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        copied.append(relative)
    return sorted(set(copied))


def _send_cycle_notifications(providers: list[str]) -> dict:
    if not os.environ.get("RESEND_API_KEY") or not os.environ.get("RESEND_FROM_EMAIL"):
        reason = "Falta RESEND_API_KEY o RESEND_FROM_EMAIL; reporte omitido."
        append_log("Core notificación: pendiente; configura Resend para habilitar correo.")
        return {"sent": False, "reason": reason}
    outcomes = {}
    try:
        if not providers:
            outcomes["urgent"] = notificar.send_notification(
                "emergency",
                "Ningún proveedor de modelo de coste cero está habilitado; configura y verifica una clave gratuita.",
            )
        outcomes["notification"] = notificar.send_notification(
            "daily",
            "Ciclo completado; ROI y borradores se muestran como estimaciones pendientes de revisión.",
        )
    except (OSError, RuntimeError, ValueError) as error:
        safe_message = redact_secrets(str(error))
        outcomes["notification"] = {"error": safe_message[:300]}
        outcomes["error"] = f"notification: {safe_message[:200]}"
        append_log(f"Core notificación: {safe_message[:300]}")
    return outcomes


def publish_state_branch() -> dict:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return {"published": False, "reason": "Fuera de GitHub Actions."}
    runner_temp = Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir())).resolve()
    worktree = runner_temp / "jarvis-state-worktree"
    if worktree.exists() or worktree.is_symlink() or not worktree.is_relative_to(runner_temp):
        raise RuntimeError("No se pudo validar la ruta temporal para persistir estado.")

    remote = _git(["ls-remote", "--heads", "origin", f"refs/heads/{STATE_BRANCH}"])
    if remote.returncode:
        raise RuntimeError(f"No se pudo consultar la rama de estado: {remote.stderr.strip()[:300]}")
    if remote.stdout.strip():
        base = f"origin/{STATE_BRANCH}"
    else:
        default_branch = os.environ.get("DEFAULT_BRANCH", "main")
        if not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", default_branch) or ".." in default_branch:
            raise RuntimeError("DEFAULT_BRANCH no tiene un formato permitido.")
        fetched_main = _git(
            [
                "fetch",
                "--no-tags",
                "origin",
                f"refs/heads/{default_branch}:refs/remotes/origin/{default_branch}",
            ]
        )
        if fetched_main.returncode:
            raise RuntimeError(f"No se pudo obtener la rama principal: {fetched_main.stderr.strip()[:300]}")
        base = f"origin/{default_branch}"
    if remote.stdout.strip():
        fetched = _git(["fetch", "--no-tags", "origin", f"refs/heads/{STATE_BRANCH}:refs/remotes/origin/{STATE_BRANCH}"])
        if fetched.returncode:
            raise RuntimeError(f"No se pudo obtener la rama de estado: {fetched.stderr.strip()[:300]}")
    added = _git(["worktree", "add", "-B", STATE_BRANCH, str(worktree), base])
    if added.returncode:
        raise RuntimeError(f"No se pudo preparar el worktree de estado: {added.stderr.strip()[:300]}")

    try:
        copied = _collect_state(worktree)
        if not copied:
            return {"published": False, "reason": "No hay estado allowlisted para publicar."}
        staged = _git(["add", "--", *copied], cwd=worktree)
        if staged.returncode:
            raise RuntimeError(f"No se pudo preparar el estado: {staged.stderr.strip()[:300]}")
        diff = _git(["diff", "--cached", "--quiet"], cwd=worktree)
        if diff.returncode == 0:
            return {"published": False, "reason": "La rama ya está actualizada."}
        if diff.returncode != 1:
            raise RuntimeError(f"No se pudo revisar el estado preparado: {diff.stderr.strip()[:300]}")

        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        committed = _git(
            [
                "-c",
                "user.name=github-actions[bot]",
                "-c",
                "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                "commit",
                "-m",
                f"jarvis: update state {stamp}",
                "-m",
                "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
            ],
            cwd=worktree,
        )
        if committed.returncode:
            raise RuntimeError(f"No se pudo confirmar el estado: {committed.stderr.strip()[:300]}")
        pushed = _git(["push", "-u", "origin", STATE_BRANCH], cwd=worktree, timeout=60)
        if pushed.returncode:
            raise RuntimeError(f"No se pudo publicar el estado: {pushed.stderr.strip()[:300]}")
        return {"published": True, "files": len(copied), "branch": STATE_BRANCH}
    finally:
        removed = _git(["worktree", "remove", "--force", str(worktree)])
        if removed.returncode:
            raise RuntimeError(f"No se pudo limpiar el worktree temporal: {removed.stderr.strip()[:200]}")


def run_cycle(*, dry_run: bool = False, skip_notification: bool = False) -> dict:
    if dry_run:
        return {
            "dry_run": True,
            "stages": [
                "heartbeat",
                "brain recall",
                "DLQ pending",
                "ideas intake",
                "allowlisted RSS scout",
                "public forum scan",
                "ROI scoring",
                "static SEO",
                "local traffic drafts",
                "lead drafts",
                "conversion counter",
                "A/B variants",
                "income activation check",
                "verified income summary",
                "treasury proposal",
                "Stripe payment setup",
                "optional local simulation",
                "one draft",
                "memory summary",
                "static dashboard",
                "daily notification",
                "state branch (disabled in dry-run)",
            ],
            "network": False,
            "writes": False,
        }

    restore = restore_state()
    outcomes = {"restore": restore}
    errors = []

    try:
        brain.init()
        outcomes["memory_recall"] = brain.recall("oportunidades estrategia borrador", limit=5)
        heartbeat.record("cloud", status="OK", details={"cycle": "phase2"})
        outcomes["heartbeat"] = heartbeat.status(warning_after=timedelta(hours=12))
        outcomes["dlq"] = dlq.stats()
        outcomes["expired"] = brain.forget_expired()
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        safe_message = redact_secrets(str(error))
        outcomes["memory"] = {"error": safe_message[:300]}
        errors.append(f"memory: {safe_message[:200]}")
        append_log(f"Core memoria: {safe_message[:300]}")

    steps = (
        ("ideas", lambda: ideas_intake.intake_ideas()),
        ("scout", lambda: income_scout.refresh_opportunities()),
        ("forums", lambda: foros_scanner.scan()),
        ("scoring", lambda: strategy_scorer.score_opportunities()),
    )
    for name, operation in steps:
        try:
            outcomes[name] = operation()
        except (OSError, RuntimeError, ValueError) as error:
            safe_message = redact_secrets(str(error))
            outcomes[name] = {"error": safe_message[:300]}
            errors.append(f"{name}: {safe_message[:200]}")
            append_log(f"Core {name}: {safe_message[:300]}")

    phase3_steps = (
        ("seo", lambda: seo_traffic_engine.update()),
        ("traffic", lambda: traffic_distributor.prepare()),
        ("leads", lambda: lead_hunter.prepare()),
        ("conversion", lambda: conversion_tracker.record(event="cycle")),
        ("ab", lambda: ab_tester.create_variants()),
        ("income_activation", lambda: income_activator.status()),
        ("income", lambda: ingresos.summary()),
        ("treasury", lambda: treasury_agent.plan()),
        ("stripe", lambda: stripe_integration.prepare()),
    )
    for name, operation in phase3_steps:
        try:
            outcomes[name] = operation()
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            safe_message = redact_secrets(str(error))
            outcomes[name] = {"error": safe_message[:300]}
            errors.append(f"{name}: {safe_message[:200]}")
            append_log(f"Core {name}: {safe_message[:300]}")

    paper_csv = os.environ.get("PAPER_TRADING_CSV")
    try:
        outcomes["paper_trading"] = paper_trading_agent.run_simulation(paper_csv)
    except (OSError, RuntimeError, ValueError) as error:
        safe_message = redact_secrets(str(error))
        outcomes["paper_trading"] = {"error": safe_message[:300]}
        errors.append(f"paper_trading: {safe_message[:200]}")
        append_log(f"Core paper trading: {safe_message[:300]}")

    providers = model_router.enabled_provider_names()
    if providers:
        try:
            outcomes["builder"] = builder_agent.build_draft()
        except (OSError, RuntimeError, ValueError) as error:
            safe_message = redact_secrets(str(error))
            outcomes["builder"] = {"error": safe_message[:300]}
            errors.append(f"builder: {safe_message[:200]}")
            append_log(f"Core builder: {safe_message[:300]}")
    else:
        outcomes["builder"] = {"created": False, "reason": "No hay modelo gratuito habilitado."}
        append_log("Core: ningún proveedor gratuito de modelos está habilitado.")

    if outcomes["builder"].get("created"):
        try:
            outcomes["product"] = product_packager.package_draft(outcomes["builder"]["path"])
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            safe_message = redact_secrets(str(error))
            outcomes["product"] = {"error": safe_message[:300]}
            errors.append(f"product: {safe_message[:200]}")

    try:
        brain.remember(
            "Ciclo completado: ideas, RSS permitidos, foros publicos y borradores locales procesados.",
            tipo="resultado",
            contexto={
                "errors": len(errors),
                "human_approval": True,
                "external_actions": False,
            },
        )
        outcomes["consolidation"] = brain.consolidate(days=1)
        outcomes["memory_summary"] = memoria_resumen.refresh()
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        safe_message = redact_secrets(str(error))
        outcomes["memory_finalize"] = {"error": safe_message[:300]}
        errors.append(f"memory_finalize: {safe_message[:200]}")

    try:
        outcomes["dashboard"] = dashboard_agent.update_dashboard()
    except (OSError, RuntimeError, ValueError) as error:
        safe_message = redact_secrets(str(error))
        outcomes["dashboard"] = {"error": safe_message[:300]}
        errors.append(f"dashboard: {safe_message[:200]}")
        append_log(f"Core dashboard: {safe_message[:300]}")

    if not skip_notification:
        notification = _send_cycle_notifications(providers)
        outcomes["notification"] = notification.get(
            "notification",
            {"sent": notification.get("sent", False), "reason": notification.get("reason", "")},
        )
        if "urgent" in notification:
            outcomes["urgent"] = notification["urgent"]
        if "error" in notification:
            errors.append(notification["error"])

    try:
        outcomes["publish"] = publish_state_branch()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        safe_message = redact_secrets(str(error))
        outcomes["publish"] = {"error": safe_message[:300]}
        errors.append(f"publish: {safe_message[:200]}")
        append_log(f"Core persistencia: {safe_message[:300]}")

    return {"outcomes": outcomes, "errors": errors, "ok": not errors}


def main() -> int:
    parser = argparse.ArgumentParser(description="Ejecuta un ciclo Jarvis seguro y acotado.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-notification", action="store_true")
    parser.add_argument("--restore-only", action="store_true")
    parser.add_argument("--persist-only", action="store_true")
    args = parser.parse_args()
    if args.restore_only and args.persist_only:
        parser.error("--restore-only y --persist-only no se pueden combinar.")
    try:
        assert_not_root()
        if args.restore_only:
            result = restore_state()
        elif args.persist_only:
            result = publish_state_branch()
        else:
            result = run_cycle(dry_run=args.dry_run, skip_notification=args.skip_notification)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1
    print(result)
    return 0 if args.dry_run or result.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
