"""Jev client for the Decisions API.

Both backends speak the same request and response body (`model`, `state`, `questions`
in; `answers`, `usage` out). OpenRouter additionally returns `id`, `provider` and
`usage.cost`, which is why it is the default: the test plan measures Jev as a service
reached through OpenRouter, alongside every comparison LLM.

- openrouter: POST {base}/alpha/decisions, model id `typesafe/jev-1.14`
- typesafe:   POST {base}/v1/systemone, model id `jev-1.14.0` (the `typesafe/` prefix is stripped)
"""

import time
from typing import Any

import httpx

from jevbench.clients.base import CallResult
from jevbench.clients.cache import ResponseCache
from jevbench.clients.retry import with_retries
from jevbench.settings import Settings, get_settings


def model_for_backend(model: str, backend: str) -> str:
    if backend == "openrouter":
        return model if "/" in model else f"typesafe/{model}"
    # The TypeSafe API wants the bare id (`jev-1.14.0`); OpenRouter wants `typesafe/jev-1.14`.
    bare = model.removeprefix("~")
    bare = bare.split("/", 1)[1] if bare.startswith("typesafe/") else bare
    return bare


class JevClient:
    def __init__(
        self,
        settings: Settings | None = None,
        cache: ResponseCache | None = None,
        client: httpx.AsyncClient | None = None,
        limits: httpx.Limits | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.cache = cache or ResponseCache("jev")
        self._client = client
        self._owns_client = client is None
        self._limits = limits

    async def __aenter__(self) -> "JevClient":
        if self._client is None:
            kwargs: dict[str, Any] = {"timeout": self.settings.request_timeout_s}
            if self._limits is not None:
                kwargs["limits"] = self._limits
            self._client = httpx.AsyncClient(**kwargs)
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()

    def _endpoint(self) -> tuple[str, str, dict[str, str]]:
        if self.settings.jev_backend == "typesafe":
            return (
                f"{self.settings.typesafe_base_url}/v1/systemone",
                self.settings.typesafe_api_key,
                {},
            )
        return (
            f"{self.settings.openrouter_base_url}/alpha/decisions",
            self.settings.openrouter_api_key,
            {"HTTP-Referer": "https://github.com/jevbench", "X-Title": "jevbench"},
        )

    async def decide(
        self,
        model: str,
        state: Any,
        questions: dict[str, Any],
        extra: dict[str, Any] | None = None,
        salt: str = "",
        use_cache: bool = True,
    ) -> CallResult:
        url, api_key, extra_headers = self._endpoint()
        body: dict[str, Any] = {
            "model": model_for_backend(model, self.settings.jev_backend),
            "state": state,
            "questions": questions,
        }
        if extra:
            body.update(extra)

        cached = self.cache.get(model, body, salt) if use_cache else None
        if cached is not None:
            now = time.time()
            return CallResult(ok=True, status=200, body=cached, t_start=now, t_end=now, cached=True)

        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", **extra_headers}

        async def send() -> httpx.Response:
            assert self._client is not None
            return await self._client.post(url, headers=headers, json=body)

        t_start = time.time()
        response, retries, error_type, error_message = await with_retries(send, self.settings.max_retries)
        t_end = time.time()

        if response is None:
            return CallResult(ok=False, status=0, t_start=t_start, t_end=t_end,
                              retries=retries, error_type=error_type, error_message=error_message)

        parsed: dict[str, Any] = {}
        headers = {key.lower(): value for key, value in response.headers.items()}
        if response.status_code == 200:
            parsed = response.json()
            if use_cache:
                self.cache.put(model, body, parsed, salt)
        else:
            error_type = error_type or f"http_{response.status_code}"
            error_message = error_message or response.text[:500]

        return CallResult(
            ok=response.status_code == 200,
            status=response.status_code,
            body=parsed,
            headers=headers,
            t_start=t_start,
            t_end=t_end,
            retries=retries,
            error_type=error_type,
            error_message=error_message,
        )
