"""Ollama's native chat API (``POST /api/chat``), the default local backend."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

import httpx

from evalkit.providers._http import optional_int, parse_response, post_json, redact_url
from evalkit.providers.base import (
    Completion,
    FinishReason,
    GenerationParams,
    Prompt,
    Provider,
    ProviderConfigError,
    ProviderError,
)

__all__ = ["DEFAULT_MAX_TOKENS", "DEFAULT_OLLAMA_HOST", "OllamaProvider", "normalize_host"]

DEFAULT_OLLAMA_HOST = "http://127.0.0.1:11434"

DEFAULT_MAX_TOKENS = 4096
"""Output cap when ``max_tokens`` isn't set (Ollama's own default is none)."""

_FINISH: dict[str, FinishReason] = {"stop": "stop", "length": "length"}

# evalkit name -> Ollama "options" name
_OPTIONS = {
    "temperature": "temperature",
    "top_p": "top_p",
    "max_tokens": "num_predict",
    "seed": "seed",
    "stop": "stop",
}


def normalize_host(host: str) -> str:
    """Accept ``OLLAMA_HOST`` the way Ollama does.

    ``localhost``, ``localhost:11434`` and ``http://localhost:11434/`` all mean
    the same server. A bare host gets Ollama's default port, an IPv6 address
    keeps its brackets (``[::1]:11434``), and the bind-all address ``0.0.0.0``
    (a common server setting) becomes loopback, because a client can't connect
    to it on every OS.
    """
    host = host.strip().rstrip("/")
    try:
        if "://" not in host:
            parts = urlsplit(f"http://{host}")
            port = parts.port or 11434
            hostname = parts.hostname or "127.0.0.1"
            if ":" in hostname:  # IPv6
                hostname = f"[{hostname}]"
            host = f"http://{hostname}:{port}"
        parts = urlsplit(host)
        parts.port  # noqa: B018 - raises ValueError for a port that isn't a number
    except ValueError as exc:  # "localhost:abc", a bare "::1", "[::1:11434"
        # Not shown: it may hold a password, and a URL that doesn't parse can't be redacted.
        raise ProviderConfigError(
            "ollama: the host (OLLAMA_HOST or --base-url) is not a valid host[:port]; "
            "e.g. 127.0.0.1:11434 or [::1]:11434"
        ) from exc
    if parts.hostname == "0.0.0.0":
        host = host.replace("0.0.0.0", "127.0.0.1", 1)
    return host


def _short_tag(name: str) -> str:
    """The name as `ollama list` shows it: lower case, no default registry or namespace,
    `:latest` when untagged (a registry port, `host:5000/x`, is not a tag)."""
    name = name.lower().removeprefix("registry.ollama.ai/").removeprefix("library/")
    return name if ":" in name.rsplit("/", 1)[-1] else f"{name}:latest"


class OllamaProvider(Provider):
    """A model served by a local (or remote) Ollama server.

    The host comes from ``host=``, else ``OLLAMA_HOST``, else
    ``http://127.0.0.1:11434``. The cache key uses the host and the model
    *tag*: if you re-pull a tag and get new weights, clear the cache.
    """

    name = "ollama"
    supported_params = frozenset(_OPTIONS)

    def __init__(
        self,
        model: str,
        *,
        host: str | None = None,
        timeout: float = 300.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(model)
        self.host = normalize_host(host or os.environ.get("OLLAMA_HOST") or DEFAULT_OLLAMA_HOST)
        self._client = httpx.AsyncClient(
            base_url=self.host,
            timeout=httpx.Timeout(timeout, connect=10.0),
            transport=transport,
        )

    def identity(self) -> dict[str, str]:
        # Two servers can hold different weights under the same tag.
        return {**super().identity(), "host": redact_url(self.host)}

    def effective_params(self, params: GenerationParams) -> dict[str, Any]:
        """The settings sent, with a default output cap when none is given.

        Ollama's own default is no cap: in the S3 sanity check one degenerate
        answer repeated a list item for 40,960 tokens (258 s) before the
        server stopped it. The cap is part of the sent settings, so it is in
        the cache key and the run manifest like any other setting.
        """
        sent = super().effective_params(params)
        sent.setdefault("max_tokens", DEFAULT_MAX_TOKENS)
        return sent

    def _options(self, params: GenerationParams) -> dict[str, Any]:
        return {_OPTIONS[k]: v for k, v in self.effective_params(params).items()}

    async def preflight(self) -> None:
        """Check that the server is up and the model is pulled, then note the server's
        build and the tag's digest in :attr:`server_info`."""
        try:
            resp = await self._client.post("/api/show", json={"model": self.model})
        except httpx.TransportError as exc:
            raise ProviderError(
                f"ollama: no server at {redact_url(self.host)} ({type(exc).__name__}). "
                "Start it with `ollama serve`, or set OLLAMA_HOST.",
                retryable=False,
            ) from exc
        if resp.status_code == 404:
            raise ProviderError(
                f"ollama: model {self.model!r} is not pulled. Run `ollama pull {self.model}`.",
                retryable=False,
                status=404,
            )
        parse_response(resp, provider=self.name)
        self.server_info = await self._server_info()

    async def _server_info(self) -> dict[str, str]:
        """Best-effort: the same tag on another build answers differently at temperature 0
        (llm-evalkit S6b), so manifests record both. A proxy without these endpoints, or an
        odd reply, just leaves a field out; it never fails the preflight."""
        info: dict[str, str] = {}
        version = await self._get_json("/api/version")
        if isinstance(version, dict) and isinstance(version.get("version"), str):
            info["version"] = version["version"]
        tags = await self._get_json("/api/tags")
        models = tags.get("models") if isinstance(tags, dict) else None
        want = _short_tag(self.model)
        for m in models if isinstance(models, list) else []:
            if not isinstance(m, dict) or not isinstance(m.get("digest"), str):
                continue
            if want in {_short_tag(str(m.get(k) or "")) for k in ("name", "model")}:
                info["digest"] = m["digest"]
                break
        return info

    async def _get_json(self, path: str) -> Any:
        """A small GET: its JSON, or None on any failure. 10 s, not the generation timeout."""
        try:
            resp = await self._client.get(path, timeout=10.0)
            return resp.json() if resp.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            return None

    async def generate(self, prompt: Prompt, params: GenerationParams) -> Completion:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": prompt.messages(),
            "stream": False,
            "options": self._options(params),
        }
        data = await post_json(self._client, "/api/chat", body, provider=self.name)
        message = data.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise ProviderError("ollama: response has no message content", retryable=False)
        raw = data.get("done_reason")
        raw = raw if isinstance(raw, str) else None
        return Completion(
            text=message["content"],
            model=str(data.get("model") or self.model),
            finish_reason=_FINISH.get(raw or "", "other"),
            raw_finish_reason=raw,
            input_tokens=optional_int(data.get("prompt_eval_count")),
            output_tokens=optional_int(data.get("eval_count")),
        )

    async def aclose(self) -> None:
        await self._client.aclose()
