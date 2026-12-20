from __future__ import annotations

import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.http_guard import get_bytes
from scripts.jarvis_common import append_log, assert_not_root, redact_secrets, write_json
from scripts.sanitize import sanitize_text

SOURCES = (
    ("hackernews", "https://news.ycombinator.com/rss"),
    ("reddit-sideproject", "https://www.reddit.com/r/sideproject/.rss"),
    ("reddit-freelance", "https://www.reddit.com/r/freelance/.rss"),
)
MAX_BYTES = 1_000_000


def _text(value: str) -> str:
    value = re.sub(r"<[^>]*>", " ", value)
    return sanitize_text(html.unescape(value), max_chars=1_500)


def scan_source(name: str, url: str) -> list[dict]:
    content = get_bytes(url, timeout=20, max_bytes=MAX_BYTES)
    upper = content.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise RuntimeError(f"Fuente {name} contiene XML bloqueado.")
    root = ET.fromstring(content)
    items = []
    for item in root.findall(".//item")[:20]:
        title = _text(next((node.text or "" for node in item if node.tag.rsplit("}", 1)[-1] == "title"), ""))
        link = next((node.text or "" for node in item if node.tag.rsplit("}", 1)[-1] == "link"), "")
        if title and link.startswith("https://"):
            items.append({"source": name, "title": title, "url": link[:2_000]})
    return items


def scan(*, dry_run: bool = False) -> dict:
    assert_not_root()
    if dry_run:
        return {"dry_run": True, "sources": [name for name, _ in SOURCES], "fetched": 0}
    found = []
    errors = []
    for name, url in SOURCES:
        try:
            found.extend(scan_source(name, url))
        except (OSError, RuntimeError, ValueError) as error:
            errors.append(f"{name}: {redact_secrets(str(error))[:200]}")
    write_json(
        "FOROS.json",
        {
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "items": found[:100],
            "errors": errors,
        },
    )
    append_log(f"Foros: {len(found)} observaciones publicas; {len(errors)} error(es).")
    return {"fetched": len(found), "errors": len(errors)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Escanea solo RSS publicos allowlisted.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        print(scan(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Foros scanner: {redact_secrets(str(error))}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
