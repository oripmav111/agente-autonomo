from __future__ import annotations

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.jarvis_common import append_log, assert_not_root, read_json, redact_secrets, write_json

FEEDS = (
    {
        "name": "remotive",
        "url": "https://remotive.com/remote-jobs/feed",
        "kind": "job",
    },
    {
        "name": "weworkremotely",
        "url": "https://weworkremotely.com/remote-jobs.rss",
        "kind": "job",
    },
    {
        "name": "hackernews",
        "url": "https://news.ycombinator.com/rss",
        "kind": "trend",
    },
)
MAX_FEED_BYTES = 1_000_000
MAX_ITEMS_PER_FEED = 30
MAX_TEXT_CHARS = 2_000
ALLOWED_HOSTS = {urlsplit(feed["url"]).hostname for feed in FEEDS}


class SameHostRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        old = urlsplit(request.full_url)
        new = urlsplit(new_url)
        if new.scheme != "https" or new.hostname != old.hostname:
            raise URLError("Redirección a otro host bloqueada.")
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


def _strip_html(value: str) -> str:
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\s+", " ", html.unescape(value)).strip()[:MAX_TEXT_CHARS]


def _child_text(item: ET.Element, *names: str) -> str:
    for child in item:
        if child.tag.rsplit("}", 1)[-1].lower() in names and child.text:
            return child.text.strip()
    return ""


def _safe_link(value: str) -> str:
    parsed = urlsplit(value.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return ""
    return urlunsplit(("https", parsed.netloc, parsed.path, parsed.query, ""))


def fetch_feed(feed: dict) -> list[dict]:
    host = urlsplit(feed["url"]).hostname
    if host not in ALLOWED_HOSTS:
        raise ValueError("El feed no está en la lista allowlist.")
    request = Request(
        feed["url"],
        headers={"User-Agent": "JarvisIncomeScout/1.0 (+https://github.com/oripmav111/agente-autonomo)"},
    )
    with build_opener(SameHostRedirectHandler()).open(request, timeout=20) as response:
        if response.geturl().startswith("https://") is False:
            raise RuntimeError(f"El feed {feed['name']} no terminó en HTTPS.")
        if urlsplit(response.geturl()).hostname != host:
            raise RuntimeError(f"El feed {feed['name']} redirigió a otro host.")
        content = response.read(MAX_FEED_BYTES + 1)
    if len(content) > MAX_FEED_BYTES:
        raise RuntimeError(f"El feed {feed['name']} supera el límite de tamaño.")
    upper = content.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise RuntimeError(f"El feed {feed['name']} contiene declaraciones XML bloqueadas.")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise RuntimeError(f"El feed {feed['name']} no contiene RSS válido.") from error

    opportunities = []
    for item in root.findall(".//item")[:MAX_ITEMS_PER_FEED]:
        title = _strip_html(_child_text(item, "title"))
        link = _safe_link(_child_text(item, "link"))
        description = _strip_html(_child_text(item, "description", "summary", "content"))
        if not title or not link:
            continue
        opportunities.append(
            {
                "id": f"{feed['name']}:{link}",
                "source": feed["name"],
                "kind": feed["kind"],
                "title": title,
                "company": _strip_html(_child_text(item, "company", "creator"))[:200],
                "location": _strip_html(_child_text(item, "location", "region"))[:200],
                "url": link,
                "summary": description,
                "published_at": _child_text(item, "pubDate")[:100],
                "payout_potential_usd": None,
                "success_probability": None,
                "effort_hours": None,
                "risk_factor": None,
                "status": "PENDIENTE_ESTIMACION_HUMANA",
            }
        )
    return opportunities


def refresh_opportunities(dry_run: bool = False) -> dict:
    if dry_run:
        return {"sources": [feed["name"] for feed in FEEDS], "fetched": 0, "dry_run": True}

    current = read_json("OPORTUNIDADES.json", {"opportunities": []})
    if not isinstance(current, dict) or not isinstance(current.get("opportunities"), list):
        raise RuntimeError("OPORTUNIDADES.json debe contener una lista opportunities.")
    existing = {
        item.get("url"): item
        for item in current["opportunities"]
        if isinstance(item, dict) and isinstance(item.get("url"), str)
    }

    found = {}
    errors = []
    for feed in FEEDS:
        try:
            for item in fetch_feed(feed):
                previous = existing.get(item["url"], {})
                for key in (
                    "payout_potential_usd",
                    "success_probability",
                    "effort_hours",
                    "risk_factor",
                    "traction_count",
                    "strategy",
                ):
                    if previous.get(key) is not None:
                        item[key] = previous[key]
                found[item["url"]] = item
        except (OSError, RuntimeError, ValueError, ET.ParseError) as error:
            errors.append(f"{feed['name']}: {redact_secrets(str(error))[:200]}")

    for url, previous in existing.items():
        if url not in found:
            found[url] = previous
    opportunities = sorted(found.values(), key=lambda item: (item.get("source", ""), item.get("title", "")))
    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": [feed["name"] for feed in FEEDS],
        "opportunities": opportunities[:200],
    }
    write_json("OPORTUNIDADES.json", result)
    if errors:
        append_log("Scout: " + "; ".join(errors))
    if not found and errors:
        raise RuntimeError("Ningún feed estuvo disponible: " + "; ".join(errors))
    return {"sources": [feed["name"] for feed in FEEDS], "fetched": len(found), "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description="Consulta solo feeds RSS públicos allowlisted.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        assert_not_root()
        result = refresh_opportunities(args.dry_run)
    except (OSError, RuntimeError, ValueError) as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1
    print(f"Scout: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
