"""Offline tests for llm_client: cache, 429 handling, rotation, validation."""
from __future__ import annotations

import json

import pytest
from pydantic import BaseModel

import config
from llm_client import LLMClient, LLMOutputError, QuotaExhausted, summarize_usage


class Answer(BaseModel):
    ok: bool


class FakeAPIError(Exception):
    def __init__(self, code, details):
        super().__init__(f"{code}")
        self.code = code
        self.details = details


PER_MINUTE = {"error": {"code": 429, "details": [
    {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
     "violations": [{"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]},
    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "7s"}]}}
PER_DAY = {"error": {"code": 429, "details": [
    {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
     "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}}


def make_client(tmp_path, script):
    calls, sleeps = [], []

    def transport(*, model, **_):
        calls.append(model)
        action = script(model, len(calls))
        if isinstance(action, Exception):
            raise action
        return {"text": action, "input_tokens": 10, "output_tokens": 5}

    client = LLMClient(transport=transport, cache_dir=tmp_path / "cache",
                       usage_log=tmp_path / "usage.jsonl", sleep=sleeps.append)
    return client, calls, sleeps


def test_success_and_cache(tmp_path):
    client, calls, _ = make_client(tmp_path, lambda m, n: '{"ok": true}')
    r1 = client.generate("planner", "hello", response_model=Answer)
    r2 = client.generate("planner", "hello", response_model=Answer)
    assert r1.parsed.ok and not r1.cached
    assert r2.cached and len(calls) == 1
    assert r1.model == config.MODEL_CHAINS["planner"][0]


def test_per_minute_429_waits_then_succeeds(tmp_path):
    script = lambda m, n: FakeAPIError(429, PER_MINUTE) if n == 1 else '{"ok": true}'
    client, calls, sleeps = make_client(tmp_path, script)
    r = client.generate("planner", "x", response_model=Answer)
    assert sleeps == [7.0]
    assert r.model == calls[0] == calls[1]


def test_daily_429_rotates_and_marks_exhausted(tmp_path):
    first = config.MODEL_CHAINS["planner"][0]
    script = lambda m, n: FakeAPIError(429, PER_DAY) if m == first else '{"ok": true}'
    client, calls, sleeps = make_client(tmp_path, script)
    r = client.generate("planner", "x", response_model=Answer)
    assert r.model == config.MODEL_CHAINS["planner"][1]
    assert first in client.exhausted_models and sleeps == []
    client.generate("planner", "y", response_model=Answer)
    assert calls.count(first) == 1  # exhausted model is skipped afterwards


def test_all_exhausted_raises(tmp_path):
    client, _, _ = make_client(tmp_path, lambda m, n: FakeAPIError(429, PER_DAY))
    with pytest.raises(QuotaExhausted):
        client.generate("planner", "x", response_model=Answer)


def test_invalid_output_rotates_then_raises(tmp_path):
    client, calls, _ = make_client(tmp_path, lambda m, n: "not json")
    with pytest.raises(LLMOutputError):
        client.generate("planner", "x", response_model=Answer)
    assert len(calls) == len(config.MODEL_CHAINS["planner"])


def test_cache_key_depends_on_model_and_config(tmp_path):
    client, _, _ = make_client(tmp_path, lambda m, n: '{"ok": true}')
    cfg = {"temperature": None, "thinking_level": "low"}
    k1 = client._cache_key("a", "p", None, cfg, [])
    k2 = client._cache_key("b", "p", None, cfg, [])
    k3 = client._cache_key("a", "p", None, {**cfg, "thinking_level": "high"}, [])
    assert len({k1, k2, k3}) == 3


def test_usage_summary(tmp_path):
    client, _, _ = make_client(tmp_path, lambda m, n: '{"ok": true}')
    client.generate("planner", "x", response_model=Answer)
    client.generate("planner", "x", response_model=Answer)
    s = summarize_usage(tmp_path / "usage.jsonl")
    first = config.MODEL_CHAINS["planner"][0]
    assert s[first]["live_ok"] == 1 and s[first]["cached"] == 1
    assert s[first]["input_tokens"] == 10
