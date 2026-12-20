from __future__ import annotations

from urllib.error import URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ALLOWED_HOSTS = frozenset(
    {
        "api.github.com",
        "github.com",
        "api.openrouter.ai",
        "generativelanguage.googleapis.com",
        "api.groq.com",
        "api.resend.com",
        "api.stripe.com",
        "buy.stripe.com",
        "checkout.stripe.com",
        "huggingface.co",
        "router.huggingface.co",
        "remotive.com",
        "weworkremotely.com",
        "news.ycombinator.com",
        "reddit.com",
        "www.reddit.com",
    }
)
MAX_RESPONSE_BYTES = 1_000_000


def validate_url(value: str) -> str:
    if not isinstance(value, str) or len(value) > 2_000:
        raise ValueError("URL ausente o demasiado larga.")
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.hostname.lower() not in ALLOWED_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise ValueError("URL fuera de la allowlist HTTPS.")
    return urlunsplit(("https", parsed.netloc, parsed.path or "/", parsed.query, ""))


class _SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        old_url = validate_url(request.full_url)
        next_url = validate_url(new_url)
        if urlsplit(old_url).hostname != urlsplit(next_url).hostname:
            raise URLError("Redirección a otro host bloqueada.")
        return super().redirect_request(request, file_pointer, code, message, headers, next_url)


def get_bytes(url: str, *, timeout: float = 10, max_bytes: int = MAX_RESPONSE_BYTES) -> bytes:
    safe_url = validate_url(url)
    if not 0 < timeout <= 30 or not 0 < max_bytes <= MAX_RESPONSE_BYTES:
        raise ValueError("Timeout o tamaño de respuesta fuera de límites.")
    request = Request(safe_url, headers={"User-Agent": "JarvisReadOnly/1.0"})
    with build_opener(_SameHostRedirect()).open(request, timeout=timeout) as response:
        final_url = validate_url(response.geturl())
        if urlsplit(final_url).hostname != urlsplit(safe_url).hostname:
            raise RuntimeError("La respuesta redirigió a otro host.")
        content = response.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise RuntimeError("La respuesta excede el límite configurado.")
    return content
