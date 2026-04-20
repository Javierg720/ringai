"""
xAI Grok LLM Provider for Sonus AI

Uses Grok-2 or Grok-Beta models via xAI's chat completions API.
OpenAI-compatible API format.
"""

import asyncio
import logging
import os
from typing import AsyncGenerator

import httpx

log = logging.getLogger(__name__)


class GrokLLMProvider:
    """xAI Grok LLM for conversational AI."""

    MODELS = {
        "grok-2": "grok-2",
        "grok-beta": "grok-beta",
        "grok-3": "grok-3",
        "grok-vision-beta": "grok-vision-beta",
    }

    CHAT_API_URL = "https://api.x.ai/v1/chat/completions"

    # SECURITY: default key is loaded from env. See sonus_ai/.env.template.
    DEFAULT_API_KEY = os.getenv("XAI_API_KEY")

    def __init__(
        self,
        api_key: str = None,
        model: str = "grok-beta",
        temperature: float = 0.7,
        max_tokens: int = 150,
    ):
        self.api_key = api_key or self.DEFAULT_API_KEY
        if not self.api_key:
            raise RuntimeError(
                "Missing required environment variable: XAI_API_KEY "
                "(or pass api_key explicitly)."
            )
        self.model = self.MODELS.get(model, model)
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = ""
        self.history: list[dict] = []
        self.max_history = 10
        self._max_history_tokens = 4000

        log.info(f"GrokLLMProvider initialized: model={self.model}")

    def set_system_prompt(self, prompt: str):
        self.system_prompt = prompt

    def set_temperature(self, temp: float):
        self.temperature = max(0.0, min(1.0, temp))

    def clear_history(self):
        self.history = []

    async def close(self):
        """Close the HTTP client."""
        pass

    def _trim_history_by_tokens(self):
        """Trim history based on estimated token count (4 chars ≈ 1 token)."""
        total_chars = sum(len(msg["content"]) for msg in self.history)
        estimated_tokens = total_chars // 4

        while estimated_tokens > self._max_history_tokens and len(self.history) > 2:
            self.history = self.history[2:]
            total_chars = sum(len(msg["content"]) for msg in self.history)
            estimated_tokens = total_chars // 4

    async def get_response(self, user_message: str) -> str:
        """Get complete response from Grok."""
        full_response = ""
        async for chunk in self.get_response_stream(user_message):
            full_response += chunk
        return full_response

    async def get_response_stream(self, user_message: str) -> AsyncGenerator[str, None]:
        """Stream response from Grok."""
        self.history.append({"role": "user", "content": user_message})

        # Trim history if needed
        if len(self.history) > self.max_history * 2:
            self.history = self.history[-self.max_history * 2:]
        self._trim_history_by_tokens()

        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history[-self.max_history * 2:])

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.CHAT_API_URL,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "messages": messages,
                        "model": self.model,
                        "temperature": self.temperature,
                        "max_tokens": self.max_tokens,
                        "stream": False,
                    },
                )

                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    self.history.append({"role": "assistant", "content": content})
                    yield content
                else:
                    log.error(f"Grok API error: {response.status_code} - {response.text[:200]}")
                    yield "Sorry, I had trouble processing that."

        except Exception as e:
            log.error(f"Grok LLM error: {e}")
            yield "Sorry, I had trouble processing that."
