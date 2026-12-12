r"""Stage and zip the submission (SUBMISSION.md): code.zip at the repository root.

    python code/package_submission.py            # builds submission-stage/ and code.zip
Excludes caches, runtime state, virtual environments and secrets.
"""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = ROOT / "code"
STAGE = ROOT / "submission-stage"
SKIP_DIRS = {".runtime", "__pycache__", ".pytest_cache", ".venv", ".git"}
SKIP_FILES = {".env"}


def main() -> int:
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir()
    n = 0
    for p in CODE.rglob("*"):
        rel = p.relative_to(CODE)
        if any(part in SKIP_DIRS for part in rel.parts) or p.name in SKIP_FILES or p.suffix in (".pyc", ".tmp"):
            continue
        if p.is_file():
            dst = STAGE / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
            n += 1
    shutil.copy2(ROOT / ".env.example", STAGE / ".env.example")
    n += 1
    out = ROOT / "code.zip"
    if out.exists():
        out.replace(ROOT / "code.previous.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(STAGE.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(STAGE).as_posix())
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        bad = [x for x in names if x.endswith(".env") or ".runtime/" in x or x.endswith(".zip")]
        assert z.testzip() is None
    for must in ("README.md", "main.py", "requirements.txt", "evaluation/evaluation.md",
                 "evaluation/usage_report.md", "cache/creatives.json"):
        if must not in names:
            print(f"MISSING: {must}")
    traces = sum(1 for x in names if x.startswith("traces/"))
    print(f"code.zip: {len(names)} files ({traces} traces), staged {n}; forbidden entries: {bad or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
