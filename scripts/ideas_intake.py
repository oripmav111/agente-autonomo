from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import (
    append_log,
    assert_not_root,
    read_json,
    read_text,
    redact_secrets,
    write_json,
    write_text,
)

MAX_IDEAS = 200
MAX_IDEA_CHARS = 2_500
REPO_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
BLOCKED_PATTERNS = (
    re.compile(r"\b(?:real|reales|realmente)\b.{0,30}\b(?:trading|trade|inversiones?)\b", re.I),
    re.compile(r"\b(?:trading|trade|inversiones?)\b.{0,30}\b(?:real|reales|con dinero)\b", re.I),
    re.compile(r"\b(?:transferir|transferencia|enviar dinero|retirar fondos)\b", re.I),
    re.compile(r"\b(?:seed phrase|frase semilla|private key|clave privada|wallet real)\b", re.I),
    re.compile(r"\b(?:cuenta bancaria|tarjeta bancaria|credenciales bancarias)\b", re.I),
    re.compile(r"\b(?:comprar|vender|operar)\b.{0,30}\b(?:cripto|crypto|bitcoin|acciones)\b", re.I),
)


class SameHostRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        from urllib.parse import urlsplit

        old, new = urlsplit(request.full_url), urlsplit(new_url)
        if new.scheme != "https" or new.hostname != old.hostname:
            raise URLError("Redirección a otro host bloqueada.")
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


def _github_request(url: str, token: str, body: dict | None = None) -> bytes:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "JarvisIdeaIntake/1.0",
    }
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with build_opener(SameHostRedirectHandler()).open(request, timeout=20) as response:
            if not response.geturl().startswith("https://api.github.com/"):
                raise RuntimeError("La API de GitHub redirigió fuera del host permitido.")
            raw = response.read(2_000_001)
    except HTTPError as error:
        detail = redact_secrets(error.read(1_000).decode("utf-8", errors="replace"))
        raise RuntimeError(f"GitHub API HTTP {error.code}: {detail[:200]}") from error
    except (URLError, TimeoutError, OSError) as error:
        raise RuntimeError(f"No se pudo consultar GitHub: {redact_secrets(str(error))[:200]}") from error
    if len(raw) > 2_000_000:
        raise RuntimeError("La respuesta de GitHub excede el límite.")
    return raw


def _split_inbox(text: str) -> list[str]:
    without_headings = re.sub(r"(?m)^#{1,6}\s+.*$", "", text)
    sections = re.split(r"(?:\n\s*---+\s*\n|\n{2,})", without_headings)
    return [section.strip()[:MAX_IDEA_CHARS] for section in sections if section.strip()][:20]


def _blocked(text: str) -> bool:
    return any(pattern.search(text) for pattern in BLOCKED_PATTERNS)


def _new_idea(source: str, external_id: str, title: str, body: str, url: str = "") -> dict:
    clean_title = redact_secrets(title.strip())[:200]
    clean_body = redact_secrets(body.strip())[:MAX_IDEA_CHARS]
    fingerprint_source = (
        f"{source}\0{external_id}"
        if source == "github_issue"
        else f"{source}\0{external_id}\0{clean_title}\0{clean_body}"
    )
    fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()
    blocked = _blocked(f"{clean_title}\n{clean_body}")
    return {
        "id": fingerprint,
        "source": source,
        "external_id": external_id,
        "title": clean_title or "Idea sin título",
        "body": clean_body,
        "url": url,
        "status": "BLOQUEADA_SEGURIDAD" if blocked else "PENDIENTE_APROBACION_HUMANA",
        "safe_alternative": (
            "Usar paper trading con saldo ficticio o preparar un borrador de producto digital."
            if blocked
            else ""
        ),
        "acknowledged": source != "github_issue",
    }


def intake_ideas(*, dry_run: bool = False, local_only: bool = False) -> dict:
    current = read_json("IDEAS.json", {"ideas": []})
    if not isinstance(current, dict) or not isinstance(current.get("ideas"), list):
        raise RuntimeError("IDEAS.json debe contener una lista ideas.")
    known_ids = {
        item.get("id")
        for item in current["ideas"]
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    candidates = []
    for content in _split_inbox(read_text("IDEAS_INBOX.md", "")):
        fingerprint = hashlib.sha256(content.encode("utf-8")).hexdigest()
        candidates.append(_new_idea("inbox", fingerprint, "Idea del inbox", content))

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    pending_acknowledgements = []
    if token and repository and not local_only and not dry_run:
        if not REPO_PATTERN.fullmatch(repository):
            raise RuntimeError("GITHUB_REPOSITORY tiene un formato no válido.")
        query = urlencode({"labels": "idea", "state": "open", "per_page": 100})
        url = f"https://api.github.com/repos/{repository}/issues?{query}"
        try:
            issues = json.loads(_github_request(url, token))
        except json.JSONDecodeError as error:
            raise RuntimeError("GitHub devolvió JSON de Issues inválido.") from error
        if not isinstance(issues, list):
            raise RuntimeError("GitHub devolvió una lista de Issues no válida.")
        for issue in issues:
            if not isinstance(issue, dict) or "pull_request" in issue:
                continue
            number = issue.get("number")
            title = issue.get("title", "")
            body = issue.get("body") or ""
            if not isinstance(number, int) or not isinstance(title, str) or not isinstance(body, str):
                continue
            idea = _new_idea("github_issue", str(number), title, body, str(issue.get("html_url", "")))
            if idea["id"] in known_ids:
                idea = next((item for item in current["ideas"] if item.get("id") == idea["id"]), idea)
            else:
                candidates.append(idea)
            if not idea.get("acknowledged", False):
                pending_acknowledgements.append((number, idea["id"], idea["status"]))

    if dry_run:
        return {"found": len(candidates), "new": 0, "dry_run": True}

    ideas = current["ideas"]
    new_count = 0
    for idea in candidates:
        if idea["id"] not in known_ids:
            ideas.append(idea)
            known_ids.add(idea["id"])
            new_count += 1
    ideas = ideas[-MAX_IDEAS:]
    write_json(
        "IDEAS.json",
        {"updated_at": datetime.now(timezone.utc).isoformat(), "ideas": ideas},
    )

    if new_count:
        tasks = read_text("TAREAS.md", "# Tareas\n")
        task_pattern = re.compile(r"(?m)^- \[( |x)\] review-ideas$")
        if task_pattern.search(tasks):
            tasks = task_pattern.sub("- [ ] review-ideas", tasks, count=1)
        else:
            tasks = tasks.rstrip() + "\n- [ ] review-ideas\n"
        write_text("TAREAS.md", tasks)

    if token and repository and not local_only:
        for number, idea_id, status in pending_acknowledgements:
            url = f"https://api.github.com/repos/{repository}/issues/{number}/comments"
            body = (
                "Idea recibida por JARVIS y clasificada como "
                f"`{status}`. Ninguna acción externa se ejecutará automáticamente; "
                "los cambios, gastos y publicaciones requieren aprobación humana."
            )
            _github_request(url, token, {"body": body})
            for idea in ideas:
                if idea.get("id") == idea_id:
                    idea["acknowledged"] = True
                    break
        if pending_acknowledgements:
            write_json(
                "IDEAS.json",
                {"updated_at": datetime.now(timezone.utc).isoformat(), "ideas": ideas},
            )

    if new_count:
        append_log(f"Ingesta: {new_count} idea(s) nueva(s); quedan para revisión humana.")
    return {
        "found": len(candidates),
        "new": new_count,
        "blocked": sum(1 for idea in ideas if idea.get("status") == "BLOQUEADA_SEGURIDAD"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Incorpora ideas sin ejecutar instrucciones externas.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--local", action="store_true", help="Lee solo IDEAS_INBOX.md.")
    args = parser.parse_args()
    try:
        assert_not_root()
        result = intake_ideas(dry_run=args.dry_run, local_only=args.local)
    except (OSError, RuntimeError, ValueError) as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1
    print(f"Ingesta de ideas: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
