"""Single entry point for every Gemini call.

Features:
- role-based model chains from config.py (planner, parser, inspector, judge)
- 429-aware retry: honours the server retry delay, rotates on daily-quota 429
- exponential backoff for transient errors, 60 s timeout per call
- disk cache keyed by hash(model_id + generation_config + prompt + media)
- token/usage logging per call to code/.runtime/usage_log.jsonl
- structured output validated with pydantic

The API key is loaded from the repo-root .env by python-dotenv and is never
read into application code, logged or printed.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

from pydantic import BaseModel, ValidationError

import config


class QuotaExhausted(RuntimeError):
    """Every model in the role's chain is out of quota (or unavailable)."""


class LLMOutputError(RuntimeError):
    """The model answered but the output failed schema validation on every model."""


@dataclass
class LLMResult:
    text: str
    parsed: Any
    model: str
    input_tokens: int
    output_tokens: int
    cached: bool
    attempts: list[dict] = field(default_factory=list)


# --- helpers -----------------------------------------------------------------

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _mime_for(path: Path) -> str:
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".mp4": "video/mp4",
    }.get(path.suffix.lower(), "application/octet-stream")


def _is_blocked(model: str) -> bool:
    return model in config.BLOCKED_MODELS or model.startswith(config.BLOCKED_MODEL_PREFIXES)


_RETRY_RE = re.compile(r"(\d+(?:\.\d+)?)s")


def _retry_delay_s(details: Any) -> float | None:
    """Extract google.rpc.RetryInfo.retryDelay ("37s") from an error payload."""
    try:
        blob = json.dumps(details)
    except (TypeError, ValueError):
        blob = str(details)
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', blob)
    if m:
        return float(m.group(1))
    m = re.search(r"retry in (\d+(?:\.\d+)?)s", blob, re.IGNORECASE)
    return float(m.group(1)) if m else None


def _is_daily_quota(details: Any) -> bool:
    try:
        blob = json.dumps(details)
    except (TypeError, ValueError):
        blob = str(details)
    return bool(re.search(r"PerDay|per[_ ]day|RequestsPerDay", blob, re.IGNORECASE))


def _quota_info(details: Any) -> list[str]:
    """quotaId=quotaValue pairs from a 429 payload (no secrets in there)."""
    try:
        blob = json.dumps(details)
    except (TypeError, ValueError):
        blob = str(details)
    ids = re.findall(r'"quotaId"\s*:\s*"([^"]+)"', blob)
    vals = re.findall(r'"quotaValue"\s*:\s*"?(\d+)"?', blob)
    return [f"{i}={v}" for i, v in zip(ids, vals)] or ids


def _schema_for(response_model: type[BaseModel] | None) -> dict | None:
    return response_model.model_json_schema() if response_model else None


# --- client ------------------------------------------------------------------

class LLMClient:
    """Thread-safe wrapper. `transport` can be injected for offline tests."""

    def __init__(
        self,
        transport: Callable[..., dict] | None = None,
        cache_dir: Path = config.LLM_CACHE_DIR,
        usage_log: Path = config.USAGE_LOG,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._transport = transport
        self._genai_client = None
        self.cache_dir = cache_dir
        self.usage_log = usage_log
        self._sleep = sleep
        self._lock = threading.Lock()
        self.exhausted_models: set[str] = set()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.usage_log.parent.mkdir(parents=True, exist_ok=True)

    # -- real transport (google-genai) --
    def _get_genai(self):
        if self._genai_client is None:
            from dotenv import load_dotenv
            from google import genai
            from google.genai import types

            load_dotenv(config.ENV_FILE)  # sets GEMINI_API_KEY in the environment
            self._genai_client = genai.Client(
                http_options=types.HttpOptions(timeout=config.REQUEST_TIMEOUT_S * 1000)
            )
        return self._genai_client

    def _genai_transport(self, *, model: str, prompt: str, system: str | None,
                         gen_config: dict, media: Sequence[Path]) -> dict:
        from google.genai import types

        client = self._get_genai()
        parts: list[Any] = []
        for path in media:
            data = path.read_bytes()
            if len(data) > 18 * 1024 * 1024:  # inline limit ~20 MB: use the Files API
                uploaded = client.files.upload(file=str(path))
                while getattr(uploaded.state, "name", "ACTIVE") == "PROCESSING":
                    time.sleep(2)
                    uploaded = client.files.get(name=uploaded.name)
                parts.append(uploaded)
            else:
                parts.append(types.Part.from_bytes(data=data, mime_type=_mime_for(path)))
        parts.append(prompt)

        cfg_kwargs: dict[str, Any] = {
            "max_output_tokens": gen_config.get("max_output_tokens"),
            "thinking_config": types.ThinkingConfig(thinking_level=gen_config["thinking_level"])
            if gen_config.get("thinking_level") else None,
        }
        if gen_config.get("temperature") is not None:
            cfg_kwargs["temperature"] = gen_config["temperature"]
        if system:
            cfg_kwargs["system_instruction"] = system
        if gen_config.get("json_schema"):
            cfg_kwargs["response_mime_type"] = "application/json"
            cfg_kwargs["response_json_schema"] = gen_config["json_schema"]

        resp = client.models.generate_content(
            model=model, contents=parts, config=types.GenerateContentConfig(**cfg_kwargs)
        )
        usage = resp.usage_metadata
        return {
            "text": resp.text or "",
            "input_tokens": int(getattr(usage, "prompt_token_count", 0) or 0),
            "output_tokens": int(getattr(usage, "candidates_token_count", 0) or 0)
            + int(getattr(usage, "thoughts_token_count", 0) or 0),
        }

    # -- cache --
    def _cache_key(self, model: str, prompt: str, system: str | None,
                   gen_config: dict, media: Sequence[Path]) -> str:
        payload = {
            "model": model,
            "config": gen_config,
            "system": system,
            "prompt": prompt,
            "media": [_file_digest(p) for p in media],
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    def _cache_get(self, key: str) -> dict | None:
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return None

    def _cache_put(self, key: str, value: dict) -> None:
        path = self.cache_dir / f"{key}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    # -- usage log --
    def _log(self, record: dict) -> None:
        line = json.dumps({"ts": _utc_now(), **record}, ensure_ascii=False)
        with self._lock:
            with self.usage_log.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(line + "\n")

    # -- public API --
    def generate(
        self,
        role: str,
        prompt: str,
        *,
        system: str | None = None,
        response_model: type[BaseModel] | None = None,
        media: Sequence[Path] = (),
        case_id: str | None = None,
        call_tag: str = "",
    ) -> LLMResult:
        chain = [m for m in config.MODEL_CHAINS[role] if not _is_blocked(m)]
        if not chain:
            raise QuotaExhausted(f"no usable model for role {role}")
        media = [Path(p) for p in media]
        gen_config = {
            "temperature": config.TEMPERATURE,
            "thinking_level": config.THINKING_LEVEL.get(role),
            "max_output_tokens": config.MAX_OUTPUT_TOKENS.get(role),
            "json_schema": _schema_for(response_model),
        }
        attempts: list[dict] = []

        # 1) cache hit on any model of the chain (rotation must not invalidate reruns)
        for model in chain:
            key = self._cache_key(model, prompt, system, gen_config, media)
            hit = self._cache_get(key)
            if hit is not None:
                parsed = self._validate(hit["text"], response_model)
                if parsed is not _INVALID:
                    self._log({"role": role, "model": model, "case_id": case_id, "tag": call_tag,
                               "cached": True, "status": "ok",
                               "input_tokens": hit["input_tokens"], "output_tokens": hit["output_tokens"]})
                    return LLMResult(hit["text"], parsed, model, hit["input_tokens"],
                                     hit["output_tokens"], True, attempts)

        # 2) live calls along the chain
        transport = self._transport or self._genai_transport
        last_error = "unknown"
        invalid_output = False
        for model in chain:
            if model in self.exhausted_models:
                continue
            key = self._cache_key(model, prompt, system, gen_config, media)
            for attempt in range(1, config.MAX_RETRIES_PER_MODEL + 1):
                try:
                    out = transport(model=model, prompt=prompt, system=system,
                                    gen_config=gen_config, media=media)
                except Exception as exc:  # noqa: BLE001 - classified below
                    code = getattr(exc, "code", None)
                    details = getattr(exc, "details", None) or str(exc)
                    rec = {"model": model, "attempt": attempt, "code": code,
                           "error": type(exc).__name__}
                    attempts.append(rec)
                    self._log({"role": role, "model": model, "case_id": case_id, "tag": call_tag,
                               "cached": False, "status": f"error_{code}", "error": type(exc).__name__,
                               "quota": _quota_info(details) if code == 429 else None,
                               "daily": _is_daily_quota(details) if code == 429 else None,
                               "input_tokens": 0, "output_tokens": 0})
                    last_error = f"{model}: {code} {type(exc).__name__}"
                    if code == 429:
                        if _is_daily_quota(details):
                            self.exhausted_models.add(model)
                            break  # rotate now
                        delay = _retry_delay_s(details)
                        if attempt < config.MAX_RETRIES_PER_MODEL:
                            self._sleep(min(delay or config.BACKOFF_BASE_S * 2 ** attempt,
                                            config.MAX_RETRY_SLEEP_S))
                            continue
                        break  # rotate after repeated per-minute 429
                    if code in (400, 401, 403, 404):
                        if code == 404:
                            self.exhausted_models.add(model)
                        break  # not retryable on this model
                    # 5xx, timeouts, network: exponential backoff with jitter
                    if attempt < config.MAX_RETRIES_PER_MODEL:
                        self._sleep(config.BACKOFF_BASE_S * 2 ** attempt + random.random())
                        continue
                    break

                parsed = self._validate(out["text"], response_model)
                self._log({"role": role, "model": model, "case_id": case_id, "tag": call_tag,
                           "cached": False,
                           "status": "ok" if parsed is not _INVALID else "invalid_output",
                           "input_tokens": out["input_tokens"], "output_tokens": out["output_tokens"]})
                if parsed is _INVALID:
                    attempts.append({"model": model, "attempt": attempt, "code": "invalid_output"})
                    invalid_output = True
                    last_error = f"{model}: invalid_output"
                    break  # try the next model once; caller's repair loop handles the rest
                self._cache_put(key, out)
                return LLMResult(out["text"], parsed, model, out["input_tokens"],
                                 out["output_tokens"], False, attempts)

        if invalid_output and not all(m in self.exhausted_models for m in chain):
            raise LLMOutputError(last_error)
        raise QuotaExhausted(f"role={role} chain exhausted; last={last_error}")

    @staticmethod
    def _validate(text: str, response_model: type[BaseModel] | None):
        if response_model is None:
            return text
        try:
            return response_model.model_validate_json(_strip_fences(text))
        except ValidationError:
            return _INVALID
        except ValueError:
            return _INVALID


_INVALID = object()


def _strip_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\n?", "", t)
        t = re.sub(r"\n?```$", "", t)
    return t


# --- usage summary (used by usage_report and the F0 quota table) -------------

def summarize_usage(usage_log: Path = config.USAGE_LOG) -> dict[str, dict[str, int]]:
    """Per-model totals of live calls, cached hits, tokens and 429s."""
    summary: dict[str, dict[str, int]] = {}
    if not usage_log.exists():
        return summary
    for line in usage_log.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        s = summary.setdefault(r["model"], {"live_ok": 0, "cached": 0, "errors_429": 0,
                                            "other_errors": 0, "input_tokens": 0, "output_tokens": 0})
        if r.get("cached"):
            s["cached"] += 1
        elif r["status"] in ("ok", "invalid_output"):
            s["live_ok"] += 1
            s["input_tokens"] += r.get("input_tokens", 0)
            s["output_tokens"] += r.get("output_tokens", 0)
        elif r["status"] == "error_429":
            s["errors_429"] += 1
        else:
            s["other_errors"] += 1
    return summary
