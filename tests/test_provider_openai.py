import asyncio
import json
import re
from typing import Any

import httpx
import pytest

from evalkit.prompts import Prompt
from evalkit.providers import (
    GenerationParams,
    OpenAICompatProvider,
    ProviderConfigError,
    ProviderError,
)

BASE = "http://llm.test:8000/v1"


def ok(content: Any = "Hello!", finish: Any = "stop", **message: Any) -> dict[str, Any]:
    return {
        "model": "served-name",
        "choices": [
            {
                "message": {"role": "assistant", "content": content, **message},
                "finish_reason": finish,
            }
        ],
        "usage": {"prompt_tokens": 9, "completion_tokens": 2},
    }


def generate(handler, *, api_key: str | None = None, params: GenerationParams | None = None):
    async def go():
        async with OpenAICompatProvider(
            "my-model", base_url=BASE + "/", api_key=api_key, transport=httpx.MockTransport(handler)
        ) as p:
            return await p.generate(
                Prompt(user="Hi", system="Be brief."), params or GenerationParams()
            )

    return asyncio.run(go())


def test_request_shape_and_auth_header() -> None:
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["url"] = str(req.url)
        seen["auth"] = req.headers.get("authorization")
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json=ok())

    out = generate(
        handler, api_key="sk-test", params=GenerationParams(temperature=0, seed=3, max_tokens=20)
    )
    assert seen["url"] == BASE + "/chat/completions"
    assert seen["auth"] == "Bearer sk-test"
    assert seen["body"] == {
        "model": "my-model",
        "messages": [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Hi"}],
        "temperature": 0,
        "seed": 3,
        "max_tokens": 20,
    }
    assert out.text == "Hello!"
    assert out.model == "served-name"
    assert (out.input_tokens, out.output_tokens) == (9, 2)
    assert out.finish_reason == "stop"


def test_no_auth_header_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["auth"] = req.headers.get("authorization")
        return httpx.Response(200, json=ok())

    generate(handler)
    assert seen["auth"] is None


@pytest.mark.parametrize(
    ("finish", "expected"),
    [("length", "length"), ("content_filter", "refusal"), ("tool_calls", "other"), (None, "other")],
)
def test_finish_reasons(finish: Any, expected: str) -> None:
    out = generate(lambda req: httpx.Response(200, json=ok(finish=finish)))
    assert out.finish_reason == expected


def test_refusal_field() -> None:
    out = generate(
        lambda req: httpx.Response(200, json=ok(content=None, refusal="I can't help with that."))
    )
    assert out.text == "I can't help with that."
    assert out.finish_reason == "refusal"


def test_null_content_without_refusal() -> None:
    out = generate(lambda req: httpx.Response(200, json=ok(content=None, finish="length")))
    assert out.text == ""
    assert out.finish_reason == "length"


def test_missing_usage() -> None:
    body = ok()
    del body["usage"]
    out = generate(lambda req: httpx.Response(200, json=body))
    assert out.input_tokens is None


@pytest.mark.parametrize(
    "body",
    [
        {"choices": []},
        {"choices": "x"},
        {"choices": [{"finish_reason": "stop"}]},
        {"choices": ["x"]},
    ],
)
def test_malformed(body: dict[str, Any]) -> None:
    with pytest.raises(ProviderError) as info:
        generate(lambda req: httpx.Response(200, json=body))
    assert info.value.retryable is False


def test_openai_error_shape() -> None:
    body = {"error": {"message": "Rate limit reached", "type": "requests"}}
    with pytest.raises(ProviderError, match="HTTP 429: Rate limit reached") as info:
        generate(lambda req: httpx.Response(429, json=body))
    assert info.value.retryable is True


# S6r: bodies in the shapes OpenRouter and LiteLLM document for an error sent
# with HTTP 200. These used to fail as "response has no choices".
@pytest.mark.parametrize(
    ("body", "message", "retryable", "status"),
    [
        (
            {"error": {"code": 502, "message": "Provider returned error", "metadata": {}}},
            "Provider returned error",
            True,
            502,
        ),
        (
            {"error": {"message": "Rate limit exceeded", "type": "None", "code": "429"}},
            "Rate limit exceeded",
            True,
            429,
        ),
        (
            {"error": {"code": 400, "message": "context length exceeded"}},
            "context length exceeded",
            False,
            400,
        ),
        ({"error": {"message": "no code given"}}, "no code given", False, None),
        ({"error": {"code": "rate_limit", "message": "slow down"}}, "slow down", False, None),
        ({"error": {"code": "4290", "message": "odd code"}}, "odd code", False, None),
        ({"error": {"code": 0, "message": "zero"}}, "zero", False, None),  # not an HTTP status
        ({"error": True}, r"\{'error': True\}", False, None),  # odd shape: the raw body
    ],
)
def test_an_error_inside_a_200_is_reported(
    body: dict[str, Any], message: str, retryable: bool, status: int | None
) -> None:
    with pytest.raises(
        ProviderError, match=f"error reported in an HTTP 200 response: {message}"
    ) as info:
        generate(lambda req: httpx.Response(200, json=body))
    assert info.value.retryable is retryable
    assert info.value.status == status


def test_an_error_inside_a_200_keeps_retry_after() -> None:
    body = {"error": {"code": 429, "message": "Rate limit exceeded"}}
    with pytest.raises(ProviderError) as info:
        generate(lambda req: httpx.Response(200, json=body, headers={"retry-after": "7"}))
    assert info.value.retry_after == 7.0


@pytest.mark.parametrize("error", [None, "", {}, {"message": "partial"}])
def test_an_answer_with_an_error_field_keeps_the_answer(error: Any) -> None:
    # An empty error, or one next to "choices", doesn't throw a usable answer away.
    assert generate(lambda req: httpx.Response(200, json={**ok(), "error": error})).text == "Hello!"


@pytest.mark.parametrize("text", ["", "The capital of"])
def test_an_error_inside_a_choice_is_not_an_answer(text: str) -> None:
    # OpenRouter's shape when the model's host fails mid-answer. It was graded and cached as
    # the model's answer: an empty one, or a fragment.
    body = ok(text, "error")
    body["choices"][0]["error"] = {"code": 502, "message": "Provider disconnected"}
    with pytest.raises(ProviderError, match="Provider disconnected") as info:
        generate(lambda req: httpx.Response(200, json=body))
    assert info.value.retryable is True


def test_an_error_next_to_empty_choices_is_reported() -> None:
    body = {"error": {"code": 429, "message": "slow down"}, "choices": []}
    with pytest.raises(ProviderError, match="slow down") as info:
        generate(lambda req: httpx.Response(200, json=body))
    assert info.value.retryable is True


def test_content_that_is_not_text_is_an_error_not_an_empty_answer() -> None:
    parts = [{"type": "text", "text": "Jakarta"}]
    with pytest.raises(ProviderError, match="content is a list, not text"):
        generate(lambda req: httpx.Response(200, json=ok(parts)))


class TestConfig:
    def test_key_required_for_openai_itself(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
        with pytest.raises(ProviderConfigError, match="OPENAI_API_KEY is not set"):
            OpenAICompatProvider("gpt-4o-mini")

    def test_env_vars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:11434/v1/")
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        p = OpenAICompatProvider("qwen2.5:7b")
        assert p.base_url == "http://127.0.0.1:11434/v1"
        assert p.identity() == {
            "provider": "openai",
            "model": "qwen2.5:7b",
            "base_url": "http://127.0.0.1:11434/v1",
        }

    def test_key_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
        monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
        assert OpenAICompatProvider("gpt-4o-mini").base_url == "https://api.openai.com/v1"

    @pytest.mark.parametrize(
        "url", ["localhost:8000/v1", "127.0.0.1:8000", "ftp://box/v1", "http://", "http://[::1/v1"]
    )
    def test_scheme_less_or_bad_base_url_is_a_config_error(self, url: str) -> None:
        # Before, "localhost:8000/v1" failed every request with a transport
        # error that looked transient, so each case was retried 4 times.
        with pytest.raises(ProviderConfigError, match="must start with http"):
            OpenAICompatProvider("m", base_url=url, api_key="")


def test_invalid_url_at_request_time_is_not_retryable() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.UnsupportedProtocol(
            "Request URL is missing an 'http://' or 'https://' protocol."
        )

    with pytest.raises(ProviderError, match="invalid URL") as info:
        generate(handler)
    assert info.value.retryable is False


# ---------------------------------------------------------------- S6q audit

SECRET_URL = "https://user:sk-SECRET@proxy.test/v1?api-key=sk-SECRET&api-version=2024"


def test_credentials_in_the_base_url_are_kept_out_of_identity_and_errors() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    async def go() -> ProviderError:
        async with OpenAICompatProvider(
            "m", base_url=SECRET_URL, transport=httpx.MockTransport(handler)
        ) as p:
            assert re.fullmatch(
                r"https://proxy\.test/v1\?\*\*\*[0-9a-f]{8}", p.identity()["base_url"]
            )
            assert "SECRET" not in json.dumps(p.manifest_info())
            with pytest.raises(ProviderError) as info:
                await p.generate(Prompt(user="Hi"), GenerationParams())
            return info.value

    error = asyncio.run(go())
    assert "SECRET" not in str(error)
    assert "cannot reach https://proxy.test/v1" in str(error)
    with pytest.raises(ProviderConfigError, match="must start with http") as bad:
        OpenAICompatProvider("m", base_url=SECRET_URL.removeprefix("https://") + "@SECRET")
    assert "SECRET" not in str(bad.value)
    # The cache key is made from the identity: another query is another server, but the
    # same server under another password is not.
    url = "https://{}@proxy.test/v1?deployment={}"
    a, b, c = (
        OpenAICompatProvider("m", base_url=url.format(*x)).identity()
        for x in [("u:1", "a"), ("u:1", "b"), ("u:2", "a")]
    )
    assert a != b
    assert a == c


def test_a_url_without_credentials_keeps_its_identity() -> None:
    # Cache keys of every existing run depend on this.
    p = OpenAICompatProvider("m", base_url="http://127.0.0.1:11434/v1/")
    assert p.identity()["base_url"] == "http://127.0.0.1:11434/v1"


def test_whitespace_around_the_api_key_is_dropped(monkeypatch: pytest.MonkeyPatch) -> None:
    # A .env saved with Windows line ends gives "sk-test\r": httpx refused to send it,
    # and the error looked like a network fault that was retried on every case.
    seen: dict[str, Any] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["auth"] = req.headers.get("authorization")
        return httpx.Response(200, json=ok())

    monkeypatch.setenv("OPENAI_API_KEY", " sk-test\r")
    generate(handler)
    assert seen["auth"] == "Bearer sk-test"


def test_a_non_ascii_api_key_is_a_config_error() -> None:
    with pytest.raises(ProviderConfigError, match="non-ASCII"):
        OpenAICompatProvider("m", base_url=BASE, api_key="sk-tést")
