"""
Unified API client for GroqCloud and OpenRouter.

Both providers expose an OpenAI-compatible chat completions endpoint,
so a single httpx-based client handles both.
"""

from __future__ import annotations

import time
import httpx

from config import (
    GROQ_API_KEY,
    GROQ_BASE_URL,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    ModelConfig,
)


class APIError(Exception):
    """Raised when an API call fails."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"HTTP {status_code}: {detail}")


def _headers_for(model: ModelConfig) -> dict[str, str]:
    if model.provider == "groq":
        return {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
    elif model.provider == "openrouter":
        return {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/risc-v-parameter-extraction",
            "X-Title": "RISC-V Parameter Extraction Benchmark",
        }
    raise ValueError(f"Unknown provider: {model.provider}")


def _base_url_for(model: ModelConfig) -> str:
    if model.provider == "groq":
        return GROQ_BASE_URL
    elif model.provider == "openrouter":
        return OPENROUTER_BASE_URL
    raise ValueError(f"Unknown provider: {model.provider}")


def chat_completion(
    model: ModelConfig,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    max_tokens: int | None = None,
    timeout: float = 120.0,
) -> dict:
    """
    Send a chat completion request and return a result dict with response
    text, token usage, and timing information.

    Returns:
        {
            "model_id": str,
            "provider": str,
            "response_text": str,
            "input_tokens": int,
            "output_tokens": int,
            "total_tokens": int,
            "latency_seconds": float,
            "error": str | None,
        }
    """
    if max_tokens is None:
        max_tokens = min(model.max_completion_tokens, 4096)

    url = f"{_base_url_for(model)}/chat/completions"
    headers = _headers_for(model)

    payload: dict = {
        "model": model.model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    result = {
        "model_id": model.model_id,
        "display_name": model.display_name,
        "provider": model.provider,
        "category": model.category,
        "response_text": "",
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "latency_seconds": 0.0,
        "error": None,
    }

    start = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
        elapsed = time.perf_counter() - start
        result["latency_seconds"] = round(elapsed, 3)

        if resp.status_code != 200:
            result["error"] = f"HTTP {resp.status_code}: {resp.text[:500]}"
            return result

        data = resp.json()
        choices = data.get("choices", [])
        if choices:
            result["response_text"] = choices[0]["message"]["content"]

        usage = data.get("usage", {})
        result["input_tokens"] = usage.get("prompt_tokens", 0)
        result["output_tokens"] = usage.get("completion_tokens", 0)
        result["total_tokens"] = usage.get("total_tokens", 0)

    except httpx.TimeoutException:
        result["latency_seconds"] = round(time.perf_counter() - start, 3)
        result["error"] = f"Request timed out after {timeout}s"
    except Exception as exc:
        result["latency_seconds"] = round(time.perf_counter() - start, 3)
        result["error"] = str(exc)

    return result
