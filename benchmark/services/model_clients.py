"""Provider clients for the supervisor-demo MVP.

Every provider is optional. Missing keys produce a clear skipped/error result rather
than preventing the page from loading.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, asdict


@dataclass
class ProviderResult:
    provider: str
    model: str
    text: str = ""
    latency_seconds: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    estimated_cost_usd: float | None = None
    error: str = ""

    def to_dict(self):
        return asdict(self)


def _cost(input_tokens, output_tokens, input_per_million, output_per_million):
    if input_tokens is None or output_tokens is None or input_per_million is None or output_per_million is None:
        return None
    return round((input_tokens / 1_000_000) * input_per_million + (output_tokens / 1_000_000) * output_per_million, 6)


def call_openai(prompt: str) -> dict:
    model = os.getenv("OPENAI_MODEL", "gpt-5.6-sol")
    key = os.getenv("OPENAI_API_KEY")
    result = ProviderResult("OpenAI", model)
    if not key:
        result.error = "OPENAI_API_KEY is not configured"
        return result.to_dict()
    try:
        from openai import OpenAI
        client = OpenAI(api_key=key)
        started = time.perf_counter()
        r = client.responses.create(model=model, input=prompt)
        result.latency_seconds = round(time.perf_counter() - started, 3)
        result.text = r.output_text or ""
        usage = getattr(r, "usage", None)
        if usage:
            result.input_tokens = getattr(usage, "input_tokens", None)
            result.output_tokens = getattr(usage, "output_tokens", None)
            result.total_tokens = getattr(usage, "total_tokens", None)
        # Defaults are editable in .env so the experiment records the actual pricing used.
        result.estimated_cost_usd = _cost(
            result.input_tokens, result.output_tokens,
            float(os.environ["OPENAI_INPUT_USD_PER_MTOK"]) if os.getenv("OPENAI_INPUT_USD_PER_MTOK") else None,
            float(os.environ["OPENAI_OUTPUT_USD_PER_MTOK"]) if os.getenv("OPENAI_OUTPUT_USD_PER_MTOK") else None,
        )
    except Exception as exc:
        result.error = f"{type(exc).__name__}: {exc}"
    return result.to_dict()


def call_gemini(prompt: str) -> dict:
    model = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
    key = os.getenv("GEMINI_API_KEY")
    result = ProviderResult("Google Gemini", model)
    if not key:
        result.error = "GEMINI_API_KEY is not configured"
        return result.to_dict()
    try:
        from google import genai
        client = genai.Client(api_key=key)
        started = time.perf_counter()
        r = client.models.generate_content(model=model, contents=prompt)
        result.latency_seconds = round(time.perf_counter() - started, 3)
        result.text = getattr(r, "text", "") or ""
        usage = getattr(r, "usage_metadata", None)
        if usage:
            result.input_tokens = getattr(usage, "prompt_token_count", None)
            result.output_tokens = getattr(usage, "candidates_token_count", None)
            result.total_tokens = getattr(usage, "total_token_count", None)
        result.estimated_cost_usd = _cost(
            result.input_tokens, result.output_tokens,
            float(os.environ["GEMINI_INPUT_USD_PER_MTOK"]) if os.getenv("GEMINI_INPUT_USD_PER_MTOK") else None,
            float(os.environ["GEMINI_OUTPUT_USD_PER_MTOK"]) if os.getenv("GEMINI_OUTPUT_USD_PER_MTOK") else None,
        )
    except Exception as exc:
        result.error = f"{type(exc).__name__}: {exc}"
    return result.to_dict()


def call_anthropic(prompt: str) -> dict:
    model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
    key = os.getenv("ANTHROPIC_API_KEY")
    result = ProviderResult("Anthropic Claude", model)
    if not key:
        result.error = "ANTHROPIC_API_KEY is not configured"
        return result.to_dict()
    try:
        from anthropic import Anthropic
        client = Anthropic(api_key=key)
        started = time.perf_counter()
        r = client.messages.create(
            model=model,
            max_tokens=int(os.getenv("ANTHROPIC_MAX_TOKENS", "1200")),
            messages=[{"role": "user", "content": prompt}],
        )
        result.latency_seconds = round(time.perf_counter() - started, 3)
        result.text = "\n".join(getattr(block, "text", "") for block in r.content if getattr(block, "text", None))
        usage = getattr(r, "usage", None)
        if usage:
            result.input_tokens = getattr(usage, "input_tokens", None)
            result.output_tokens = getattr(usage, "output_tokens", None)
            if result.input_tokens is not None and result.output_tokens is not None:
                result.total_tokens = result.input_tokens + result.output_tokens
        result.estimated_cost_usd = _cost(
            result.input_tokens, result.output_tokens,
            float(os.environ["ANTHROPIC_INPUT_USD_PER_MTOK"]) if os.getenv("ANTHROPIC_INPUT_USD_PER_MTOK") else None,
            float(os.environ["ANTHROPIC_OUTPUT_USD_PER_MTOK"]) if os.getenv("ANTHROPIC_OUTPUT_USD_PER_MTOK") else None,
        )
    except Exception as exc:
        result.error = f"{type(exc).__name__}: {exc}"
    return result.to_dict()


def generate_all(prompt: str) -> list[dict]:
    # Sequential calls keep the implementation easy to demonstrate. Parallelisation
    # is a later optimisation and should be reported separately in latency studies.
    return [call_openai(prompt), call_gemini(prompt), call_anthropic(prompt)]
