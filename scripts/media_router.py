from __future__ import annotations

import html
from pathlib import Path

from scripts.jarvis_common import append_log, assert_not_root, safe_path, write_text


def make_image_placeholder(relative_path: str, label: str = "Contenido pendiente de aprobación") -> Path:
    assert_not_root()
    target = safe_path(relative_path)
    if target.suffix.lower() != ".svg" or not target.is_relative_to(safe_path("site")):
        raise ValueError("El placeholder SVG debe guardarse bajo site/.")
    clean_label = html.escape(label[:200])
    document = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" '
        'viewBox="0 0 640 360" role="img">'
        '<rect width="640" height="360" fill="#18242c"/>'
        f'<text x="32" y="185" fill="#ffffff" font-family="sans-serif" font-size="24">{clean_label}</text>'
        "</svg>"
    )
    write_text(target.relative_to(safe_path(".")).as_posix(), document)
    append_log("Media router: se generó un placeholder local; no se llamó a proveedores externos.")
    return target


def generate_image(*, prompt: str = "", output_path: str | None = None) -> dict:
    assert_not_root()
    if not prompt.strip():
        raise ValueError("Falta una descripción para el placeholder.")
    if not output_path:
        return {"status": "SKIPPED", "reason": "No hay destino local configurado; no se llamó a APIs."}
    path = make_image_placeholder(output_path)
    return {"status": "PLACEHOLDER", "path": path.relative_to(safe_path(".")).as_posix()}


def generate_video(*, prompt: str = "") -> dict:
    assert_not_root()
    if not prompt.strip():
        raise ValueError("Falta una descripción para el video.")
    return {
        "status": "SKIPPED",
        "reason": "No se ejecuta ffmpeg ni se contactan servicios de video automáticamente.",
    }
