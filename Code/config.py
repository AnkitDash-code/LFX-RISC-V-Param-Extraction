"""
Configuration for RISC-V parameter extraction model testing.

Defines all GroqCloud and OpenRouter models to test, along with API settings.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


@dataclass
class ModelConfig:
    """Configuration for a single model."""
    model_id: str
    display_name: str
    provider: str  # "groq" or "openrouter"
    context_window: int
    max_completion_tokens: int
    category: str  # "production", "preview", "system", "free"
    is_chat_model: bool = True
    notes: str = ""


# ---------------------------------------------------------------------------
# GroqCloud models
# ---------------------------------------------------------------------------

GROQ_MODELS: list[ModelConfig] = [
    # Production models
    ModelConfig(
        model_id="llama-3.1-8b-instant",
        display_name="Meta Llama 3.1 8B Instant",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=131_072,
        category="production",
    ),
    ModelConfig(
        model_id="llama-3.3-70b-versatile",
        display_name="Meta Llama 3.3 70B Versatile",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=32_768,
        category="production",
    ),
    ModelConfig(
        model_id="meta-llama/llama-guard-4-12b",
        display_name="Meta Llama Guard 4 12B",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=1_024,
        category="production",
        notes="Safety / content-moderation model; may not follow extraction prompts.",
    ),
    ModelConfig(
        model_id="openai/gpt-oss-120b",
        display_name="OpenAI GPT OSS 120B",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=65_536,
        category="production",
    ),
    ModelConfig(
        model_id="openai/gpt-oss-20b",
        display_name="OpenAI GPT OSS 20B",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=65_536,
        category="production",
    ),
    # Production systems (agentic compound models)
    ModelConfig(
        model_id="groq/compound",
        display_name="Groq Compound",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=8_192,
        category="system",
        notes="Agentic system with web search / code execution tools.",
    ),
    ModelConfig(
        model_id="groq/compound-mini",
        display_name="Groq Compound Mini",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=8_192,
        category="system",
        notes="Agentic system (mini) with web search / code execution tools.",
    ),
    # Preview models (text chat only; skipping audio/TTS/safety-only models)
    ModelConfig(
        model_id="meta-llama/llama-4-maverick-17b-128e-instruct",
        display_name="Meta Llama 4 Maverick 17B 128E",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=8_192,
        category="preview",
    ),
    ModelConfig(
        model_id="meta-llama/llama-4-scout-17b-16e-instruct",
        display_name="Meta Llama 4 Scout 17B 16E",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=8_192,
        category="preview",
    ),
    ModelConfig(
        model_id="moonshotai/kimi-k2-instruct-0905",
        display_name="Moonshot AI Kimi K2",
        provider="groq",
        context_window=262_144,
        max_completion_tokens=16_384,
        category="preview",
    ),
    ModelConfig(
        model_id="qwen/qwen3-32b",
        display_name="Alibaba Cloud Qwen3 32B",
        provider="groq",
        context_window=131_072,
        max_completion_tokens=40_960,
        category="preview",
    ),
]

# ---------------------------------------------------------------------------
# OpenRouter free models
# ---------------------------------------------------------------------------

OPENROUTER_MODELS: list[ModelConfig] = [
    ModelConfig(
        model_id="nousresearch/hermes-3-llama-3.1-405b:free",
        display_name="Nous Hermes 3 405B Instruct (free)",
        provider="openrouter",
        context_window=131_072,
        max_completion_tokens=4_096,
        category="free",
    ),
    ModelConfig(
        model_id="google/gemma-3n-e2b-it:free",
        display_name="Google Gemma 3n 2B (free)",
        provider="openrouter",
        context_window=8_192,
        max_completion_tokens=4_096,
        category="free",
    ),
    ModelConfig(
        model_id="qwen/qwen3-4b:free",
        display_name="Qwen3 4B (free)",
        provider="openrouter",
        context_window=41_000,
        max_completion_tokens=4_096,
        category="free",
    ),
    ModelConfig(
        model_id="google/gemma-3-12b-it:free",
        display_name="Google Gemma 3 12B (free)",
        provider="openrouter",
        context_window=33_000,
        max_completion_tokens=4_096,
        category="free",
    ),
    ModelConfig(
        model_id="meta-llama/llama-3.2-3b-instruct:free",
        display_name="Meta Llama 3.2 3B Instruct (free)",
        provider="openrouter",
        context_window=131_072,
        max_completion_tokens=4_096,
        category="free",
    ),
    ModelConfig(
        model_id="google/gemma-3-4b-it:free",
        display_name="Google Gemma 3 4B (free)",
        provider="openrouter",
        context_window=33_000,
        max_completion_tokens=4_096,
        category="free",
    ),
    ModelConfig(
        model_id="google/gemma-3n-e4b-it:free",
        display_name="Google Gemma 3n 4B (free)",
        provider="openrouter",
        context_window=8_192,
        max_completion_tokens=4_096,
        category="free",
    ),
]

ALL_MODELS = GROQ_MODELS + OPENROUTER_MODELS
