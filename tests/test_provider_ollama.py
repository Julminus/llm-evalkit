import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from evalkit.prompts import Prompt
from evalkit.providers import GenerationParams, OllamaProvider, ProviderError
from evalkit.providers.ollama import DEFAULT_MAX_TOKENS, normalize_host

Handler = Callable[[httpx.Request], httpx.Response]

OK_BODY = {
    "model": "qwen2.5:7b",
    "message": {"role": "assistant", "content": "Halo!"},
    "done": True,
    "done_reason": "stop",
    "prompt_eval_count": 21,
    "eval_count": 3,
}


def provider(handler: Handler, **kwargs: Any) -> OllamaProvider:
    return OllamaProvider(
        "qwen2.5:7b",
        host="http://ollama.test:11434",
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


def generate(
    p: OllamaProvider, params: GenerationParams | None = None, prompt: Prompt | None = None
):
    async def go():
        async with p:
            return await p.generate(
                prompt or Prompt(user="Halo", system="Singkat."), params or GenerationParams()
            )

    return asyncio.run(go())


def test_request_shape_and_option_mapping() -> None:
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["url"] = str(req.url)
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json=OK_BODY)

    params = GenerationParams(temperature=0, seed=7, max_tokens=50, top_p=0.9, stop=("###",))
    out = generate(provider(handler), params)
    assert seen["url"] == "http://ollama.test:11434/api/chat"
    assert seen["body"] == {
        "model": "qwen2.5:7b",
        "messages": [
            {"role": "system", "content": "Singkat."},
            {"role": "user", "content": "Halo"},
        ],
        "stream": False,
        "options": {"temperature": 0, "seed": 7, "num_predict": 50, "top_p": 0.9, "stop": ["###"]},
    }
    assert out.text == "Halo!"
    assert out.finish_reason == "stop"
    assert (out.input_tokens, out.output_tokens) == (21, 3)
    assert out.model == "qwen2.5:7b"


def test_unset_params_are_not_sent_except_an_output_cap() -> None:
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json=OK_BODY)

    generate(provider(handler))
    # Ollama's own default is no cap, which let one answer run to 40,960 tokens.
    assert seen["body"]["options"] == {"num_predict": DEFAULT_MAX_TOKENS}


def test_default_output_cap_is_in_the_cache_key_and_overridable() -> None:
    p = provider(lambda req: httpx.Response(200, json=OK_BODY))
    assert p.effective_params(GenerationParams()) == {"max_tokens": DEFAULT_MAX_TOKENS}
    assert p.effective_params(GenerationParams(max_tokens=50)) == {"max_tokens": 50}
    assert p.ignored_params(GenerationParams()) == []


@pytest.mark.parametrize(
    ("raw", "expected"), [("length", "length"), ("load", "other"), (None, "other")]
)
def test_finish_reason_mapping(raw: str | None, expected: str) -> None:
    body = {**OK_BODY, "done_reason": raw}
    out = generate(provider(lambda req: httpx.Response(200, json=body)))
    assert out.finish_reason == expected
    assert out.raw_finish_reason == raw


def test_missing_token_counts_are_none() -> None:
    body = {"message": {"content": "x"}, "done_reason": "stop", "eval_count": True}
    out = generate(provider(lambda req: httpx.Response(200, json=body)))
    assert out.input_tokens is None
    assert out.output_tokens is None  # a bool is not a token count
    assert out.model == "qwen2.5:7b"  # falls back to the requested model


@pytest.mark.parametrize(
    ("status", "retryable"), [(404, False), (400, False), (429, True), (500, True), (503, True)]
)
def test_http_errors_are_classified(status: int, retryable: bool) -> None:
    handler = lambda req: httpx.Response(status, json={"error": "model 'x' not found"})  # noqa: E731
    with pytest.raises(ProviderError) as info:
        generate(provider(handler))
    assert info.value.retryable is retryable
    assert info.value.status == status
    assert "model 'x' not found" in str(info.value)


def test_retry_after_is_passed_through() -> None:
    handler = lambda req: httpx.Response(429, headers={"Retry-After": "4"}, text="busy")  # noqa: E731
    with pytest.raises(ProviderError) as info:
        generate(provider(handler))
    assert info.value.retry_after == 4.0
    assert "busy" in str(info.value)


@pytest.mark.parametrize(
    "exc",
    [httpx.ConnectError("refused"), httpx.ReadTimeout("slow"), httpx.RemoteProtocolError("x")],
)
def test_transport_errors_are_retryable(exc: Exception) -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        raise exc

    with pytest.raises(ProviderError) as info:
        generate(provider(handler))
    assert info.value.retryable is True


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not json"),
        httpx.Response(200, json=["a", "list"]),
        httpx.Response(200, json={"done": True}),
        httpx.Response(200, json={"message": {"content": None}}),
    ],
)
def test_malformed_responses_are_not_retryable(response: httpx.Response) -> None:
    with pytest.raises(ProviderError) as info:
        generate(provider(lambda req: response))
    assert info.value.retryable is False


def test_an_ollama_error_inside_a_200_is_reported() -> None:
    # S6r: used to fail as "response has no message content".
    body = {"error": "model requires more system memory (9.2 GiB) than is available (4.1 GiB)"}
    with pytest.raises(ProviderError, match=r"HTTP 200 response: model requires more") as info:
        generate(provider(lambda req: httpx.Response(200, json=body)))
    assert info.value.retryable is False


def test_error_detail_falls_back_to_reason_phrase() -> None:
    with pytest.raises(ProviderError, match="HTTP 502: Bad Gateway"):
        generate(provider(lambda req: httpx.Response(502)))


def test_error_detail_with_unexpected_json() -> None:
    with pytest.raises(ProviderError, match=r"HTTP 500: \{'oops': 1\}"):
        generate(provider(lambda req: httpx.Response(500, json={"oops": 1})))


TAGS = {
    "models": [
        {"name": "llama3.1:8b", "model": "llama3.1:8b", "digest": "46e0c10c"},
        {"name": "qwen2.5:7b", "model": "qwen2.5:7b", "digest": "845dbda0"},
        {"name": "bge-m3:latest", "model": "bge-m3:latest", "digest": "79076464"},
    ]
}


def server(version: Any = None, tags: Any = None) -> Handler:
    """/api/show succeeds; /api/version and /api/tags answer as given (None: 404)."""

    def handler(req: httpx.Request) -> httpx.Response:
        path = req.url.path
        if path == "/api/show":
            return httpx.Response(200, json={"details": {}})
        body = {"/api/version": version, "/api/tags": tags}[path]
        if isinstance(body, Exception):
            raise body
        if isinstance(body, httpx.Response):
            return body
        return httpx.Response(404) if body is None else httpx.Response(200, json=body)

    return handler


class TestPreflight:
    def run(self, handler: Handler, model: str = "qwen2.5:7b") -> dict[str, str]:
        async def go():
            async with OllamaProvider(
                model, host="http://ollama.test:11434", transport=httpx.MockTransport(handler)
            ) as p:
                await p.preflight()
                return p.server_info

        return asyncio.run(go())

    def test_ok(self) -> None:
        seen: list[tuple[str, str, Any]] = []

        def handler(req: httpx.Request) -> httpx.Response:
            seen.append((req.method, req.url.path, json.loads(req.content or b"null")))
            return server(version={"version": "0.40.18"}, tags=TAGS)(req)

        info = self.run(handler)
        assert seen == [
            ("POST", "/api/show", {"model": "qwen2.5:7b"}),
            ("GET", "/api/version", None),
            ("GET", "/api/tags", None),
        ]
        assert info == {"version": "0.40.18", "digest": "845dbda0"}

    @pytest.mark.parametrize(
        ("model", "digest"),
        [
            ("bge-m3", "79076464"),  # untagged means :latest
            ("library/qwen2.5:7b", "845dbda0"),
            ("registry.ollama.ai/library/qwen2.5:7b", "845dbda0"),
            ("QWEN2.5:7B", "845dbda0"),
        ],
    )
    def test_model_names_match_the_listed_tag(self, model: str, digest: str) -> None:
        info = self.run(server(version={"version": "1"}, tags=TAGS), model=model)
        assert info == {"version": "1", "digest": digest}

    def test_short_tag(self) -> None:
        from evalkit.providers.ollama import _short_tag

        assert _short_tag("host:5000/x") == "host:5000/x:latest"
        assert _short_tag("user/x:tag") == "user/x:tag"

    @pytest.mark.parametrize(
        ("version", "tags", "expected"),
        [
            (None, None, {}),  # a proxy without either endpoint
            ({"version": "1"}, {"models": []}, {"version": "1"}),  # tag not listed
            (["odd"], TAGS, {"digest": "845dbda0"}),  # one bad endpoint doesn't hide the other
            ({"version": "1"}, {"models": [{"name": "qwen2.5:7b"}]}, {"version": "1"}),
            (httpx.ConnectError("gone"), TAGS, {"digest": "845dbda0"}),
            ({"version": "1"}, httpx.Response(200, text="not json"), {"version": "1"}),
            ({"version": 3}, {"models": ["x", None, {"a": 1}]}, {}),  # wrong types, no raise
            (None, {"models": {"a": 1}}, {}),
            (None, {"models": [{"name": "qwen2.5:7b", "digest": None}]}, {}),
        ],
    )
    def test_server_info_is_best_effort(self, version: Any, tags: Any, expected: dict) -> None:
        assert self.run(server(version=version, tags=tags)) == expected

    def test_model_not_pulled(self) -> None:
        with pytest.raises(ProviderError, match=r"Run `ollama pull qwen2\.5:7b`"):
            self.run(lambda req: httpx.Response(404, json={"error": "not found"}))

    def test_server_down(self) -> None:
        def handler(req: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("refused")

        with pytest.raises(ProviderError, match="ollama serve"):
            self.run(handler)

    def test_other_error(self) -> None:
        with pytest.raises(ProviderError, match="HTTP 500"):
            self.run(lambda req: httpx.Response(500, json={"error": "boom"}))


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("localhost", "http://localhost:11434"),
        ("localhost:8080", "http://localhost:8080"),
        ("0.0.0.0", "http://127.0.0.1:11434"),
        ("http://0.0.0.0:11434/", "http://127.0.0.1:11434"),
        ("https://ollama.example.com", "https://ollama.example.com"),
        ("  http://box:11434/  ", "http://box:11434"),
        ("[::1]:11434", "http://[::1]:11434"),
        ("[::1]", "http://[::1]:11434"),
    ],
)
def test_normalize_host(given: str, expected: str) -> None:
    assert normalize_host(given) == expected


def test_ipv6_host_reaches_the_server() -> None:
    seen: dict[str, str] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["url"] = str(req.url)
        return httpx.Response(200, json={"message": {"content": "ok"}, "done_reason": "stop"})

    p = OllamaProvider("m", host="[::1]:11434", transport=httpx.MockTransport(handler))
    assert generate(p).text == "ok"
    assert seen["url"] == "http://[::1]:11434/api/chat"


def test_identity_includes_the_host() -> None:
    # Two servers can hold different weights under the same tag, so their
    # responses must not share cache entries.
    a = OllamaProvider("qwen2.5:7b", host="http://box-a:11434")
    b = OllamaProvider("qwen2.5:7b", host="http://box-b:11434")
    assert a.identity() == {
        "provider": "ollama",
        "model": "qwen2.5:7b",
        "host": "http://box-a:11434",
    }
    assert a.identity() != b.identity()


def test_host_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OLLAMA_HOST", "gpu-box:11500")
    assert OllamaProvider("m").host == "http://gpu-box:11500"
    monkeypatch.delenv("OLLAMA_HOST")
    assert OllamaProvider("m").host == "http://127.0.0.1:11434"


def test_credentials_in_the_host_are_kept_out_of_identity_and_errors() -> None:
    p = OllamaProvider("m", host="http://user:SECRET@gpu.test:11434")
    assert p.identity()["host"] == "http://gpu.test:11434"

    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    async def go() -> None:
        async with OllamaProvider(
            "m", host="http://user:SECRET@gpu.test:11434", transport=httpx.MockTransport(handler)
        ) as q:
            await q.preflight()

    with pytest.raises(ProviderError) as info:
        asyncio.run(go())
    assert "SECRET" not in str(info.value)
    assert "no server at http://gpu.test:11434" in str(info.value)


@pytest.mark.parametrize(
    "host",
    [
        "localhost:abc",
        "::1",
        "user:SECRET@gpu:x",
        "http://u:SECRET@localhost:abc",
        "[::1:11434",
        "http://localhost:abc/?token=x@SECRET",
        "http://localhost:abc/#SECRET",
    ],
)
def test_a_host_without_a_valid_port_is_a_config_error(host: str) -> None:
    from evalkit.providers import ProviderConfigError

    with pytest.raises(ProviderConfigError, match="not a valid host") as info:
        normalize_host(host)
    assert "SECRET" not in str(info.value)
