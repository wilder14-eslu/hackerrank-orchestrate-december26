r"""Starter entry point kept for compatibility: runs the evaluator and the usage report.

    python code/evaluation/main.py [--judge N]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evaluation import evaluate, usage_report  # noqa: E402

if __name__ == "__main__":
    rc = evaluate.main()
    sys.argv = sys.argv[:1]
    raise SystemExit(rc or usage_report.main())
