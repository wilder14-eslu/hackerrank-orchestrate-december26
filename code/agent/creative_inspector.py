r"""Creative Inspector (offline, once per media file).

Sends each image/video (with native audio) to the inspector model chain and
caches a structured description in code/cache/creatives.json, keyed by the
media path used in ads.sqlite (e.g. "media/starbucks/x.mp4"). A file that fails
is stored as {"status": "uninspected", ...} and the run continues.

PowerShell, repo root:
    .\.venv\Scripts\python code\agent\creative_inspector.py --limit 2   # check
    .\.venv\Scripts\python code\agent\creative_inspector.py             # all 88
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from pydantic import BaseModel, Field  # noqa: E402

import config  # noqa: E402
from llm_client import LLMClient, LLMOutputError, QuotaExhausted  # noqa: E402

PROMPT_VERSION = "inspector-v1"

SYSTEM = (
    "You are a meticulous ad creative analyst. Describe only what is visible or audible in the "
    "file. Never guess performance. Quote on-screen text and spoken words verbatim. "
    "Timestamps are measured from the start of the video, format MM:SS or MM:SS.s."
)


class Scene(BaseModel):
    start: str = Field(description="MM:SS start of the scene")
    end: str = Field(description="MM:SS end of the scene")
    visual: str = Field(description="What is shown: people, product, objects, background, motion")
    on_screen_text: list[str] = Field(default_factory=list, description="Verbatim text visible in this scene")
    audio: str = Field(default="", description="Voice-over/dialogue verbatim, or music/sfx description")


class CreativeInspection(BaseModel):
    media_type: str = Field(description="image or video")
    summary: str = Field(description="One-sentence description of the creative")
    first_frame_or_opening: str = Field(description="What appears first (image: main subject)")
    product_shown: str = Field(description="Which product/app/service is shown and how")
    people: str = Field(default="", description="People visible, what they do")
    on_screen_text: list[str] = Field(default_factory=list, description="All verbatim text in the creative")
    cta_shown: str = Field(default="", description="Any call to action shown or said in the creative itself")
    offer_or_price: str = Field(default="", description="Any offer, price, incentive or promise shown")
    brand_cues: str = Field(default="", description="Logos, colors, brand names visible")
    product_reveal_time: str | None = Field(default=None, description="Video: MM:SS when the product first appears")
    scenes: list[Scene] = Field(default_factory=list, description="Video only: chronological scenes")
    image_details: list[str] = Field(default_factory=list, description="Image only: notable visual details")
    audio_summary: str = Field(default="", description="Video only: voice-over/music summary")


def media_paths() -> list[str]:
    conn = sqlite3.connect(f"file:{config.SQLITE_FILES['ads'].as_posix()}?mode=ro", uri=True)
    rows = set()
    for (mp,) in conn.execute("SELECT media_path FROM ads WHERE media_path != ''"):
        rows |= {x.strip() for x in mp.splitlines() if x.strip()}  # carousels: one path per line
    conn.close()
    on_disk = {str(p.relative_to(config.DATASET_DIR).as_posix()) for p in config.MEDIA_DIR.rglob("*")
               if p.is_file()}
    missing = rows - on_disk
    if missing:
        print(f"warning: {len(missing)} media paths referenced in ads.sqlite are not on disk")
    return sorted(on_disk)


def duration_s(path: Path) -> float | None:
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True,
                             timeout=20)
        return round(float(out.stdout.strip()), 2)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def inspect_one(client: LLMClient, rel: str) -> dict:
    path = config.DATASET_DIR / rel
    is_video = path.suffix.lower() == ".mp4"
    dur = duration_s(path) if is_video else None
    prompt = (
        f"[{PROMPT_VERSION}] Inspect this {'video ad (watch and listen)' if is_video else 'image ad'}.\n"
        + (f"Video duration: {dur} seconds. Keep every timestamp within it.\n" if dur else "")
        + "Fill every field. For videos, list scenes in order with start/end timestamps, verbatim "
          "on-screen text and audio. For images, list notable visual details (subject, objects, "
          "background, composition, crop, text placement)."
    )
    res = client.generate("inspector", prompt, system=SYSTEM, response_model=CreativeInspection,
                          media=[path], call_tag=f"inspect:{rel}")
    data = res.parsed.model_dump()
    data.update({"status": "inspected", "model": res.model, "duration_s": dur,
                 "prompt_version": PROMPT_VERSION, "source_id": rel})
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="inspect at most N new files")
    ap.add_argument("--only", nargs="*", default=None, help="specific media paths")
    ap.add_argument("--retry-failed", action="store_true")
    args = ap.parse_args()

    cache = json.loads(config.CREATIVES_CACHE.read_text(encoding="utf-8")) if config.CREATIVES_CACHE.exists() else {}
    todo = args.only or media_paths()
    todo = [p for p in todo if p not in cache or (args.retry_failed and cache[p].get("status") != "inspected")]
    if args.limit:
        todo = todo[: args.limit]
    client = LLMClient()
    ok = failed = 0
    for i, rel in enumerate(todo, 1):
        try:
            cache[rel] = inspect_one(client, rel)
            ok += 1
            print(f"[{i}/{len(todo)}] OK   {rel} ({cache[rel]['model']})")
        except (QuotaExhausted, LLMOutputError) as exc:
            cache[rel] = {"status": "uninspected", "error": type(exc).__name__, "source_id": rel}
            failed += 1
            print(f"[{i}/{len(todo)}] FAIL {rel}: {exc}")
            if isinstance(exc, QuotaExhausted):
                print("Quota exhausted for the whole inspector chain; stopping. Rerun later to resume.")
                break
        config.CREATIVES_CACHE.parent.mkdir(parents=True, exist_ok=True)
        config.CREATIVES_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True),
                                          encoding="utf-8", newline="\n")
    total = sum(1 for v in cache.values() if v.get("status") == "inspected")
    print(f"\nThis run: {ok} inspected, {failed} failed. Cache: {total}/{len(media_paths())} inspected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
