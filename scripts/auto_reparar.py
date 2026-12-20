import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import daemon_autonomo as agent
from scripts import model_router


MAX_ATTEMPTS = 3
ROOT = agent.ROOT


def run_git(arguments: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        env=agent.safe_environment(),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def publish_fix_branch(task_id: str, targets: tuple) -> str:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return "Parche probado localmente; no se creó ni subió una rama automáticamente."

    run_id = os.environ.get("GITHUB_RUN_ID", "")
    run_attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "1")
    if not re.fullmatch(r"[0-9]+", run_id) or not re.fullmatch(r"[0-9]+", run_attempt):
        raise RuntimeError("No se pudo validar el identificador de ejecución de Actions.")

    branch = f"fix/auto-repair-{run_id}-{run_attempt}"
    result = run_git(["switch", "--create", branch])
    if result.returncode:
        raise RuntimeError(f"No se pudo crear la rama de reparación: {result.stderr.strip()}")

    target_names = [path.resolve().relative_to(ROOT).as_posix() for path in targets]
    staged = run_git(["add", "--", *target_names])
    if staged.returncode:
        raise RuntimeError(f"No se pudieron preparar los archivos reparados: {staged.stderr.strip()}")

    commit = run_git(
        [
            "-c",
            "user.name=github-actions[bot]",
            "-c",
            "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit",
            "-m",
            f"fix: repair {task_id}",
            "-m",
            "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>",
        ]
    )
    if commit.returncode:
        raise RuntimeError(f"No se pudo confirmar el parche: {commit.stderr.strip()}")

    pushed = run_git(["push", "-u", "origin", branch])
    if pushed.returncode:
        raise RuntimeError(f"No se pudo subir la rama {branch}: {pushed.stderr.strip()}")
    return f"Parche probado y subido a la rama {branch}; requiere revisión humana."


def repair_task(task_id: str, failure_output: str, dry_run: bool) -> tuple[bool, str]:
    if dry_run:
        return False, "Dry-run: no se solicitaron ni aplicaron parches."
    if not agent.source_is_clean():
        return False, "No se solicitó parche porque scripts/ tiene cambios locales."
    if not model_router.enabled_provider_names():
        return False, "No hay proveedor gratuito habilitado; no se solicitó un parche."

    latest_failure = failure_output
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            source_files = agent.patch_sources(latest_failure)
            patch = agent.request_patch(
                task_id,
                f"Intento de reparación {attempt} de {MAX_ATTEMPTS}.\n{latest_failure}",
                source_files,
            )
            targets = agent.validate_patch(patch, source_files)
            fixed, message, _artifact = agent.apply_and_verify_patch(
                patch, task_id, source_files
            )
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            latest_failure = agent.redact_secrets(str(error))
            continue

        if fixed:
            try:
                branch_message = publish_fix_branch(task_id, targets)
            except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                return False, (
                    f"El parche pasó la comprobación, pero no se publicó la rama: "
                    f"{agent.redact_secrets(str(error))}"
                )
            return True, f"Intento {attempt}: {message} {branch_message}"
        latest_failure = message

    return False, f"No se reparó tras {MAX_ATTEMPTS} intentos. Último resultado: {latest_failure}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Repara fallos de comprobaciones con diffs limitados y reversibles."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Ejecuta comprobaciones sin llamar a OpenRouter ni modificar archivos.",
    )
    args = parser.parse_args()

    if hasattr(os, "geteuid") and os.geteuid() == 0:
        print("El reparador se niega a ejecutarse como root.", file=sys.stderr)
        return 1
    if agent.TASKS_FILE.is_symlink() or agent.LOG_FILE.is_symlink():
        print("TAREAS.md y LOG.md no pueden ser enlaces simbólicos.", file=sys.stderr)
        return 1

    try:
        pending = agent.parse_tasks(agent.TASKS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        message = f"No se pudieron leer tareas seguras: {agent.redact_secrets(str(error))}"
        if not args.dry_run:
            agent.append_log(message)
        print(message, file=sys.stderr)
        return 1

    task_ids = ["run-tests"]
    task_ids.extend(task_id for _, task_id in pending if task_id not in task_ids)
    reports = []
    failed = False
    for task_id in task_ids:
        result = agent.run_task(task_id)
        if result.succeeded:
            reports.append(f"{task_id}: pasó; no se requirió reparación.")
            continue

        repaired, detail = repair_task(task_id, result.output, args.dry_run)
        reports.append(f"{task_id}: {'reparado' if repaired else 'falló'} — {detail}")
        failed = failed or not repaired

    summary = "\n".join(reports) if reports else "No había tareas que reparar."
    if not args.dry_run:
        agent.append_log(f"Auto-reparación:\n{summary}")
    print(summary)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
