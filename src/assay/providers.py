"""Model providers for the `llm` target and the rubric judge.

provider     endpoint                                   key env var
anthropic    api.anthropic.com/v1/messages              ANTHROPIC_API_KEY
openrouter   openrouter.ai/api/v1 (OpenAI-compatible)   OPENROUTER_API_KEY
groq         api.groq.com/openai/v1                     GROQ_API_KEY
nvidia       integrate.api.nvidia.com/v1                NVIDIA_API_KEY
google       generativelanguage.googleapis.com (OpenAI-compatible endpoint)  GEMINI_API_KEY
ollama       ${OLLAMA_URL:-http://localhost:11434}/v1   (none)
mock         offline, deterministic: for tests and demos

complete(provider, model, prompt, system=None) -> {"text", "input_tokens", "output_tokens"}
"""
from __future__ import annotations

import json
import os
import urllib.request

OPENAI_COMPAT = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY"),
    "google": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    "ollama": (None, None),
}


class ProviderError(Exception):
    pass


def _post(url, body, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _mock(model, prompt, system):
    """mock/upper -> uppercase prompt · mock/lower -> lowercase · mock/echo -> prompt
    mock/json:<payload> -> returns <payload> verbatim (e.g. a judge verdict)."""
    if model.startswith("json:"):
        text = model[5:]
    elif model == "upper":
        text = prompt.upper()
    elif model == "lower":
        text = prompt.lower()
    elif model == "echo":
        text = prompt
    else:
        raise ProviderError(f"unknown mock model {model}")
    return {"text": text, "input_tokens": len(prompt.split()), "output_tokens": len(text.split())}


def complete(provider: str, model: str, prompt: str, system: str | None = None,
             max_tokens: int = 1024, temperature: float = 0.0, timeout: float = 120) -> dict:
    if provider == "mock":
        return _mock(model, prompt, system)
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY") or _missing("ANTHROPIC_API_KEY")
        body = {"model": model, "max_tokens": max_tokens, "temperature": temperature,
                "messages": [{"role": "user", "content": prompt}]}
        if system:
            body["system"] = system
        r = _post("https://api.anthropic.com/v1/messages", body,
                  {"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout)
        text = "".join(b.get("text", "") for b in r.get("content", []))
        u = r.get("usage", {})
        return {"text": text, "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens")}
    if provider in OPENAI_COMPAT:
        base, key_env = OPENAI_COMPAT[provider]
        if provider == "ollama":
            base = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/v1"
            headers = {}
        else:
            headers = {"Authorization": f"Bearer {os.environ.get(key_env) or _missing(key_env)}"}
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        r = _post(f"{base}/chat/completions",
                  {"model": model, "messages": msgs, "max_tokens": max_tokens, "temperature": temperature},
                  headers, timeout)
        u = r.get("usage") or {}
        return {"text": r["choices"][0]["message"]["content"] or "",
                "input_tokens": u.get("prompt_tokens"), "output_tokens": u.get("completion_tokens")}
    raise ProviderError(f"unknown provider {provider}")


def _missing(var):
    raise ProviderError(f"missing env {var}")


def cost(usage: dict, price: dict | None) -> float | None:
    """price = {"in": USD per 1M input tokens, "out": USD per 1M output tokens}"""
    if not price or usage.get("input_tokens") is None:
        return 0.0 if price == {"in": 0, "out": 0} else None
    return round((usage["input_tokens"] * price.get("in", 0) + (usage.get("output_tokens") or 0) * price.get("out", 0)) / 1e6, 6)
