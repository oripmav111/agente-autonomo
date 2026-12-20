from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts import daemon_autonomo, jarvis_core, notificar
from scripts.jarvis_common import (
    ROOT,
    append_log,
    assert_not_root,
    read_text,
    redact_secrets,
    write_text,
)

MAX_OUTPUT = 4_000
API_ENV_KEYS = (
    "OPENROUTER_API_KEY",
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "HF_TOKEN",
)


def _run_tests() -> subprocess.CompletedProcess:
    environment = daemon_autonomo.safe_environment()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=240,
        check=False,
    )


def _append_pending(message: str) -> None:
    current = read_text("PENDIENTES_SEMANA.md", "# Pendientes de la semana\n")
    stamp = datetime.now(timezone.utc).date().isoformat()
    entry = f"\n- [{stamp}] {redact_secrets(message)[:1_000]}\n"
    write_text("PENDIENTES_SEMANA.md", (current.rstrip() + entry)[-50_000:])


def run_doctor(*, dry_run: bool = False) -> dict:
    if dry_run:
        return {"dry_run": True, "tests": False, "repairs": False, "writes": False}

    restored = jarvis_core.restore_state()
    tests = _run_tests()
    output = "\n".join(part for part in (tests.stdout, tests.stderr) if part)
    if tests.returncode == 0:
        append_log("Doctor: pruebas pasaron; no se requirió reparación.")
        outcome = {"tests_passed": True, "repaired": False}
    else:
        environment = daemon_autonomo.safe_environment()
        for key in API_ENV_KEYS:
            if os.environ.get(key):
                environment[key] = os.environ[key]
        repair = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "auto_reparar.py")],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
        repair_output = "\n".join(part for part in (repair.stdout, repair.stderr) if part)
        if repair.returncode == 0:
            append_log("Doctor: pruebas reparadas y verificadas; la rama requiere revisión humana.")
            outcome = {"tests_passed": False, "repaired": True}
        else:
            detail = redact_secrets(repair_output or output)[-MAX_OUTPUT:]
            _append_pending(f"Doctor no pudo reparar automáticamente: {detail}")
            append_log(f"Doctor requiere revisión humana: {detail[-500:]}")
            try:
                notificar.send_notification(
                    "emergency",
                    f"Fallo crítico de pruebas; la reparación no pasó. Extracto: {detail[-800:]}",
                )
            except (OSError, RuntimeError, ValueError) as error:
                append_log(f"Doctor no pudo enviar aviso urgente: {redact_secrets(str(error))[:300]}")
            outcome = {"tests_passed": False, "repaired": False, "output": detail}

    try:
        outcome["restore"] = restored
        outcome["state"] = jarvis_core.publish_state_branch()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        outcome["state_error"] = redact_secrets(str(error))[:300]
        append_log(f"Doctor no pudo persistir estado: {outcome['state_error']}")
    return outcome


def main() -> int:
    parser = argparse.ArgumentParser(description="Ejecuta pruebas y solicita reparaciones acotadas.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        result = run_doctor(dry_run=args.dry_run)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1
    print(result)
    return 0 if args.dry_run or result.get("tests_passed", True) or result.get("repaired") else 1


if __name__ == "__main__":
    raise SystemExit(main())
