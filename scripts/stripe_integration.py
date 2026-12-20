from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts.http_guard import validate_url
from scripts.jarvis_common import append_log, assert_not_root, read_text, redact_secrets, write_json


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        raise URLError("Redirecciones HTTP bloqueadas para Stripe.")


def read_payment_link() -> str:
    objective = read_text("OBJETIVO.md", "")
    for line in objective.splitlines():
        if line.lower().startswith("- enlace de cobro:"):
            value = line.split(":", 1)[1].strip()
            if value.lower().startswith("http"):
                return value
    return ""


def validate_payment_link(link: str) -> str:
    if not link:
        return ""
    parsed = urlsplit(link)
    if (
        parsed.scheme != "https"
        or parsed.hostname != "buy.stripe.com"
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise ValueError("ENLACE_COBRO debe ser un Payment Link HTTPS de buy.stripe.com.")
    return validate_url(link)


def validate_return_url(link: str) -> str:
    parsed = urlsplit(link)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or len(link) > 2_000
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Las URLs success/cancel deben ser HTTPS sin credenciales.")
    return link


def prepare(*, dry_run: bool = False) -> dict:
    assert_not_root()
    link = validate_payment_link(read_payment_link())
    secret = os.environ.get("STRIPE_SECRET_KEY", "")
    approved = os.environ.get("STRIPE_CHECKOUT_APPROVED") == "true"
    price_id = os.environ.get("STRIPE_PRICE_ID", "")
    if link:
        result = {
            "mode": "payment_link",
            "payment_link": link,
            "checkout_created": False,
            "status": "PENDIENTE_APROBACION_PUBLICACION",
        }
    elif secret and approved and price_id:
        result = {
            "mode": "checkout",
            "payment_link": "",
            "checkout_created": False,
            "status": "LISTO_PARA_CHECKOUT_OPT_IN",
        }
    else:
        result = {
            "mode": "none",
            "payment_link": "",
            "checkout_created": False,
            "status": "FALTA_ENLACE_O_APROBACION",
        }
    if dry_run:
        return {"dry_run": True, "writes": False, "stripe": result}
    write_json("OFERTAS_COBRO.json", result)
    append_log("Stripe: configuración preparada sin claves ni cobro automático.")
    return result


def create_checkout_session(*, success_url: str, cancel_url: str, dry_run: bool = False) -> dict:
    assert_not_root()
    secret = os.environ.get("STRIPE_SECRET_KEY", "")
    price_id = os.environ.get("STRIPE_PRICE_ID", "")
    approved = os.environ.get("STRIPE_CHECKOUT_APPROVED") == "true"
    if not approved:
        return {"created": False, "reason": "Checkout deshabilitado sin STRIPE_CHECKOUT_APPROVED=true."}
    if not secret or not price_id:
        return {"created": False, "reason": "Faltan STRIPE_SECRET_KEY o STRIPE_PRICE_ID."}
    success = validate_return_url(success_url)
    cancel = validate_return_url(cancel_url)
    if dry_run:
        return {"dry_run": True, "created": False, "writes": False}

    payload = urlencode({
        "mode": "payment",
        "line_items[0][price]": price_id,
        "line_items[0][quantity]": "1",
        "success_url": success,
        "cancel_url": cancel,
    }).encode("utf-8")
    request = Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=payload,
        headers={
            "Authorization": f"Bearer {secret}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with build_opener(_NoRedirect()).open(request, timeout=20) as response:
            raw = response.read(1_000_001)
    except Exception as error:
        raise RuntimeError("Stripe rechazó o no respondió a la preparación de Checkout.") from error
    if len(raw) > 1_000_000:
        raise RuntimeError("La respuesta de Stripe excede el límite.")
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("url"), str):
        raise RuntimeError("Stripe no devolvió una URL de Checkout válida.")
    checkout_url = validate_url(data["url"])
    append_log("Stripe: Checkout Session preparada; nunca se registró la clave.")
    return {"created": True, "url": checkout_url}


def main() -> int:
    parser = argparse.ArgumentParser(description="Preparación segura de cobro Stripe.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--success-url", default="")
    parser.add_argument("--cancel-url", default="")
    args = parser.parse_args()
    try:
        if args.success_url or args.cancel_url:
            if not args.success_url or not args.cancel_url:
                raise ValueError("Success y cancel URL deben configurarse juntas.")
            print(create_checkout_session(
                success_url=args.success_url,
                cancel_url=args.cancel_url,
                dry_run=args.dry_run,
            ))
        else:
            print(prepare(dry_run=args.dry_run))
        return 0
    except (OSError, RuntimeError, TypeError, ValueError, json.JSONDecodeError) as error:
        print(redact_secrets(str(error)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
