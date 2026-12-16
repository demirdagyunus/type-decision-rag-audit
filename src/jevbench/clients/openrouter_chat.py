"""OpenRouter chat completions client.

Every comparison LLM goes through here with the plan's reproducibility rules:
a single pinned provider, fallbacks disabled, `require_parameters` so only endpoints
that honour `json_schema` and `logprobs` answer, temperature 0 and a fixed seed.
"""

import time
from typing import Any

import httpx

from jevbench.clients.base import CallResult
from jevbench.clients.cache import ResponseCache
from jevbench.clients.retry import with_retries
from jevbench.settings import Settings, get_settings


def error_body(response: httpx.Response) -> str:
    """The provider's error text. OpenRouter nests the upstream reason under error.metadata.raw."""
    text = response.text.strip()
    if not text:
        request_id = response.headers.get("x-request-id") or response.headers.get("cf-ray") or "-"
        return f"HTTP {response.status_code} with an empty body (request {request_id})"
    try:
        error = response.json().get("error") or {}
    except ValueError:
        return text[:1000]
    raw = (error.get("metadata") or {}).get("raw")
    message = str(error.get("message") or text)
    return f"{message} | upstream: {raw}"[:1000] if raw else message[:1000]


class OpenRouterChatClient:
    def __init__(
        self,
        settings: Settings | None = None,
        cache: ResponseCache | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.cache = cache or ResponseCache("openrouter-chat")
        self._client = client
        self._owns_client = client is None

    async def __aenter__(self) -> "OpenRouterChatClient":
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.settings.request_timeout_s)
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()

    async def complete(self, body: dict[str, Any], salt: str = "") -> CallResult:
        model = str(body.get("model", ""))
        cached = self.cache.get(model, body, salt)
        if cached is not None:
            now = time.time()
            return CallResult(ok=True, status=200, body=cached, t_start=now, t_end=now, cached=True)

        url = f"{self.settings.openrouter_base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "Content-Type": "application/json",
        }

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
        if response.status_code == 200:
            parsed = response.json()
            self.cache.put(model, body, parsed, salt)
        else:
            error_type = error_type or f"http_{response.status_code}"
            error_message = error_message or error_body(response)

        return CallResult(
            ok=response.status_code == 200,
            status=response.status_code,
            body=parsed,
            t_start=t_start,
            t_end=t_end,
            retries=retries,
            error_type=error_type,
            error_message=error_message,
        )

    @staticmethod
    def build_body(
        model: str,
        messages: list[dict[str, str]],
        json_schema: dict[str, Any],
        schema_name: str,
        provider: str | None = None,
        quantization: str | None = None,
        temperature: float = 0.0,
        seed: int = 42,
        logprobs: bool = True,
        top_logprobs: int = 5,
        caps: Any = None,
        reasoning: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """`caps` (a ModelCaps) drops parameters the pinned provider rejects.

        Without it every parameter is sent, which is what Block A does. With it, a
        provider that does not support `temperature`, `seed` or `logprobs` never sees
        them, because `require_parameters` would otherwise make the request fail.
        """
        provider_block: dict[str, Any] = {"allow_fallbacks": False, "require_parameters": True}
        if provider:
            provider_block["order"] = [provider]
        if quantization:
            provider_block["quantizations"] = [quantization]
        body: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "provider": provider_block,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": schema_name, "strict": True, "schema": json_schema},
            },
        }
        if caps is None or caps.allows("temperature"):
            body["temperature"] = temperature
        if caps is None or caps.allows("seed"):
            body["seed"] = seed
        if logprobs and (caps is None or caps.allows("logprobs")):
            body["logprobs"] = True
            body["top_logprobs"] = top_logprobs
        if reasoning and (caps is None or caps.allows("reasoning")):
            body["reasoning"] = reasoning
        return body
