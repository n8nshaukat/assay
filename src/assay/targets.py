"""Targets: how a case's input reaches the system under test.

python  -> callable(input_dict) returning output
shell   -> command run in workdir; input JSON on stdin; stdout parsed as JSON (else raw text)
http    -> JSON request; JSON response
static  -> output already recorded in the case (input.output); for replay/judged cases
"""
from __future__ import annotations

import importlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

_ENV = re.compile(r"\$\{([A-Z0-9_]+)\}")


class MissingEnv(Exception):
    pass


def interpolate(value, missing: set):
    """Replace ${VAR} in strings (recursively); collect names that are unset."""
    if isinstance(value, str):
        def sub(m):
            v = os.environ.get(m.group(1))
            if v is None:
                missing.add(m.group(1))
                return m.group(0)
            return v
        return _ENV.sub(sub, value)
    if isinstance(value, dict):
        return {k: interpolate(v, missing) for k, v in value.items()}
    if isinstance(value, list):
        return [interpolate(v, missing) for v in value]
    return value


def _parse(text: str):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text.strip()


def call(target: dict, payload, suite_dir: Path, timeout: float):
    kind = target["type"]
    if kind == "python":
        path = (suite_dir / target.get("path", ".")).resolve()
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
        mod_name, fn_name = target["callable"].split(":")
        fn = getattr(importlib.import_module(mod_name), fn_name)
        return fn(payload)
    if kind == "shell":
        cmd = payload.get("cmd") if isinstance(payload, dict) and "cmd" in payload else target["cmd"]
        workdir = Path(os.path.expanduser(target.get("workdir", "."))) if target.get("workdir") else suite_dir
        if not workdir.is_absolute():
            workdir = (suite_dir / workdir).resolve()
        env = dict(os.environ, ASSAY_SUITE_DIR=str(suite_dir))
        proc = subprocess.run(cmd, shell=True, cwd=workdir, input=json.dumps(payload),
                              capture_output=True, text=True, timeout=timeout, env=env)
        out = _parse(proc.stdout)
        if proc.returncode != 0 and not isinstance(out, dict):
            raise RuntimeError(f"exit {proc.returncode}: {proc.stderr.strip()[:300] or proc.stdout.strip()[:300]}")
        return out
    if kind == "http":
        req = dict(target)
        if isinstance(payload, dict):
            req.update({k: v for k, v in payload.items() if k in ("url", "method", "body", "headers")})
        data = json.dumps(req["body"]).encode() if req.get("body") is not None else None
        r = urllib.request.Request(req["url"], data=data, method=req.get("method", "GET"),
                                   headers={"Content-Type": "application/json", **req.get("headers", {})})
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return _parse(resp.read().decode())
    if kind == "llm":
        from . import providers
        provider = os.environ.get("ASSAY_PROVIDER") or target.get("provider")
        model = os.environ.get("ASSAY_MODEL") or target.get("model")
        if not (provider and model):
            raise ValueError("llm target needs provider+model (target fields, or set by `assay sweep`)")
        data = payload if isinstance(payload, dict) else {"input": payload}
        prompt = target["prompt"].format(**{k: (v if isinstance(v, str) else json.dumps(v)) for k, v in data.items()})
        r = providers.complete(provider, model, prompt, target.get("system"), target.get("max_tokens", 1024))
        out = _parse(r["text"]) if target.get("parse", "text") == "json" else r["text"].strip()
        price = (json.loads(os.environ["ASSAY_PRICE"]) if os.environ.get("ASSAY_PRICE") else target.get("price"))
        meta = {"model": model, "provider": provider, "cost_usd": providers.cost(r, price)}
        return {"value": out, "_meta": meta} if not isinstance(out, dict) else {**out, "_meta": meta}
    if kind == "static":
        return payload.get("output") if isinstance(payload, dict) else payload
    raise ValueError(f"unknown target type {kind}")
