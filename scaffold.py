#!/usr/bin/env python3
"""Backward-compatible script runner (`python scaffold.py`).

Prefer installing the package (`pipx install .` or `pip install -e .`)
and running `django-scaffold` or `djs` directly from anywhere.
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent / "src"
if _SRC_DIR.is_dir() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from django_scaffold.cli import run  # noqa: E402

if __name__ == "__main__":
    run()
