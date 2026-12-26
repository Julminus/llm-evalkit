"""Shared JSON-over-HTTP plumbing for the Ollama and OpenAI-compatible providers.

Turns every transport or HTTP failure into a :class:`ProviderError` with the
right ``retryable`` flag, so the providers themselves only deal with the
happy-path response shape.
"""

from __future__ import annotations

import hashlib
from typing import Any
from urllib.parse import urlsplit

import httpx

from evalkit.providers.base import (
    RETRYABLE_STATUS,
    ProviderConfigError,
    ProviderError,
    parse_retry_after,
)

_MAX_DETAIL = 300


def require_http_url(url: str, *, provider: str) -> str:
    """Return ``url`` without a trailing slash, or raise if it isn't http(s)://host.

    Without this, ``--base-url localhost:8000/v1`` fails on every request
    with a transport error that looks transient and gets retried.
    """
    url = url.strip().rstrip("/")
    try:
        parts = urlsplit(url)
        valid = parts.scheme in {"http", "https"} and bool(parts.netloc)
    except ValueError:  # "http://[::1/v1"
        valid = False
    if not valid:
        # Not shown: it may hold a password, and a URL that doesn't parse can't be redacted.
        raise ProviderConfigError(
            f"{provider}: the base URL must start with http:// or https://, "
            "e.g. http://127.0.0.1:8000/v1"
        )
    return url


def redact_url(url: str) -> str:
    """``url`` without what may be a credential: a user and password, and the query.

    For every place a server URL is written or shown (manifest, cache entry, error).
    A URL without either comes back unchanged, so its cache keys don't move. The query
    leaves a short digest: it can pick the server or model behind the URL
    (``?deployment=a``), and the cache key is made from this, so ``?deployment=b`` must
    not get a's replies.
    """
    parts = urlsplit(url)
    if "@" not in parts.netloc and not parts.query:
        return url
    digest = hashlib.sha256(parts.query.encode("utf-8", "surrogatepass")).hexdigest()[:8]
    query = f"***{digest}" if parts.query else ""
    return parts._replace(netloc=parts.netloc.rpartition("@")[2], query=query).geturl()


def error_detail(resp: httpx.Response) -> str:
    """The most useful one-line explanation in an error response body."""
    try:
        data = resp.json()
    except ValueError:
        text = resp.text.strip()
        return text[:_MAX_DETAIL] if text else resp.reason_phrase
    return _reported(data)


def _reported(data: object) -> str:
    """The error message in a decoded body."""
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, str):  # Ollama: {"error": "model 'x' not found"}
            return err[:_MAX_DETAIL]
        if isinstance(err, dict) and isinstance(err.get("message"), str):  # OpenAI shape
            return str(err["message"])[:_MAX_DETAIL]
    return str(data)[:_MAX_DETAIL]


async def post_json(
    client: httpx.AsyncClient,
    url: str,
    body: dict[str, Any],
    *,
    provider: str,
) -> dict[str, Any]:
    """POST ``body`` as JSON and return the decoded JSON object."""
    try:
        resp = await client.post(url, json=body)
    except httpx.TimeoutException as exc:
        raise ProviderError(f"{provider}: request timed out", retryable=True) from exc
    except (httpx.UnsupportedProtocol, httpx.InvalidURL) as exc:
        # A configuration error, not a transient one: retrying won't help.
        raise ProviderError(f"{provider}: invalid URL ({exc})", retryable=False) from exc
    except httpx.TransportError as exc:  # connection refused, reset, DNS, protocol errors
        raise ProviderError(
            f"{provider}: cannot reach {redact_url(str(client.base_url))} ({type(exc).__name__})",
            retryable=True,
        ) from exc
    return parse_response(resp, provider=provider)


def parse_response(resp: httpx.Response, *, provider: str) -> dict[str, Any]:
    """Raise ProviderError for an error status or an ``error`` in the body, else
    return the JSON object."""
    if resp.status_code >= 400:
        raise ProviderError(
            f"{provider}: HTTP {resp.status_code}: {error_detail(resp)}",
            retryable=resp.status_code in RETRYABLE_STATUS,
            status=resp.status_code,
            retry_after=parse_retry_after(resp.headers.get("retry-after")),
        )
    try:
        data = resp.json()
    except ValueError as exc:
        raise ProviderError(f"{provider}: response is not JSON", retryable=False) from exc
    if not isinstance(data, dict):
        raise ProviderError(f"{provider}: expected a JSON object in the response", retryable=False)
    # Some servers and proxies (OpenRouter, LiteLLM) report a failure inside a 200.
    # A body that also has an answer (OpenAI "choices", Ollama "message") keeps it.
    if data.get("error") and not data.get("choices") and "message" not in data:
        raise reported_error(
            data,
            provider=provider,
            where=f"an HTTP {resp.status_code} response",
            retry_after=parse_retry_after(resp.headers.get("retry-after")),
        )
    return data


def reported_error(
    data: dict[str, Any], *, provider: str, where: str, retry_after: float | None = None
) -> ProviderError:
    """The failure in ``data["error"]``, retryable by the same policy as an HTTP status."""
    err = data.get("error")
    code = str(err.get("code")) if isinstance(err, dict) else ""
    is_status = len(code) == 3 and code.isascii() and code.isdigit() and code[0] in "12345"
    status = int(code) if is_status else None
    return ProviderError(
        f"{provider}: error reported in {where}: {_reported(data)}",
        retryable=status in RETRYABLE_STATUS,
        status=status,
        retry_after=retry_after,
    )


def optional_int(value: object) -> int | None:
    """Token counts are optional in every API; keep them only if they are ints."""
    return value if isinstance(value, int) and not isinstance(value, bool) else None
