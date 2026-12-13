"""Small provider interface so the model host can be swapped."""

import json
from collections.abc import AsyncIterator
from typing import Protocol

import httpx

from .config import Settings


class LLMError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code  # "busy" or "unavailable"


class LLM(Protocol):
    def stream(self, messages: list[dict]) -> AsyncIterator[str]: ...


class GroqLLM:
    URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, settings: Settings):
        self.s = settings

    async def stream(self, messages: list[dict]) -> AsyncIterator[str]:
        error = LLMError("unavailable")
        for model in (self.s.groq_model, self.s.groq_fallback_model):
            sent = False
            try:
                async for text in self._one(model, messages):
                    sent = True
                    yield text
                if sent:
                    return
                error = LLMError("unavailable")
            except LLMError as exc:
                error = exc
            except (httpx.HTTPError, ValueError, KeyError):
                error = LLMError("unavailable")
            if sent:  # never restart an answer halfway through
                break
        raise error

    async def _one(self, model: str, messages: list[dict]) -> AsyncIterator[str]:
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "temperature": 0.2,
            "max_completion_tokens": self.s.max_output_tokens,
        }
        if model.startswith("openai/gpt-oss"):
            payload |= {"reasoning_effort": "low", "include_reasoning": False}
        headers = {"Authorization": f"Bearer {self.s.groq_api_key}"}
        async with httpx.AsyncClient(timeout=self.s.request_timeout_s) as client:
            async with client.stream("POST", self.URL, json=payload, headers=headers) as res:
                if res.status_code != 200:
                    raise LLMError("busy" if res.status_code == 429 else "unavailable")
                async for line in res.aiter_lines():
                    if not line.startswith("data: ") or line == "data: [DONE]":
                        continue
                    choices = json.loads(line[6:]).get("choices") or []
                    if choices and (text := choices[0].get("delta", {}).get("content")):
                        yield text
