r"""Online smoke test: one tiny structured call per configured model.

Run from the repo root (PowerShell):  .\.venv\Scripts\python code\smoke_test.py
Uses ~7 requests in total. Never prints the API key.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pydantic import BaseModel  # noqa: E402

import config  # noqa: E402
from llm_client import LLMClient, _schema_for  # noqa: E402


class Ping(BaseModel):
    ok: bool
    model_family: str


def main() -> int:
    client = LLMClient()
    prompt = 'Return JSON with ok=true and model_family="gemini".'
    models = sorted({m for chain in config.MODEL_CHAINS.values() for m in chain})
    print(f"{'MODEL':<26} {'STATUS':<14} {'IN':>6} {'OUT':>6}")
    failures = 0
    for model in models:
        try:
            out = client._genai_transport(
                model=model, prompt=prompt, system=None,
                gen_config={"temperature": config.TEMPERATURE, "thinking_level": "low",
                            "max_output_tokens": 256, "json_schema": _schema_for(Ping)},
                media=[])
            Ping.model_validate_json(out["text"])
            print(f"{model:<26} {'OK':<14} {out['input_tokens']:>6} {out['output_tokens']:>6}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            code = getattr(exc, "code", "")
            print(f"{model:<26} {('ERR ' + str(code)).strip():<14} {type(exc).__name__}")

    # Full path: chain + cache + usage log
    r1 = client.generate("planner", prompt, response_model=Ping, call_tag="smoke")
    r2 = client.generate("planner", prompt, response_model=Ping, call_tag="smoke")
    print(f"\ngenerate(planner): model={r1.model} cached_first={r1.cached} cached_second={r2.cached}")
    print(f"usage log: {config.USAGE_LOG.relative_to(config.REPO_ROOT)}")
    print(f"models failing: {failures}/{len(models)}")
    return 0 if r2.cached else 1


if __name__ == "__main__":
    raise SystemExit(main())
