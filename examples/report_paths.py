"""Where generated reports go, and why they are not tracked.

Reports are outputs. They carry a generation timestamp, they change whenever the
corpus or a probe changes, and -- for a real case -- they repeat case facts.
Tracking them meant every test run risked a dirty working tree, and meant the
published repository carried the case's own analysis.

`LEX_REPORT_DIR` selects the directory. The default `reports/` is git-ignored.
Tests point it at a temporary directory, so `unittest discover` cannot write into
the checkout at all.
"""

from __future__ import annotations

import os
import pathlib
from typing import Union

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent

#: Output directory for generated JSON/Markdown reports.
REPORT_DIR = pathlib.Path(
    os.environ.get("LEX_REPORT_DIR", str(ROOT_DIR / "reports"))
)


def report_path(name: str) -> pathlib.Path:
    """Absolute path of a report file, creating the directory if needed.

    Creation is deliberate: a generator that fails because a directory is
    missing produces a confusing error instead of its actual finding.
    """
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    return REPORT_DIR / name


def as_path(value: Union[str, os.PathLike]) -> pathlib.Path:
    """Normalise a caller-supplied path (tests pass patched values here)."""
    return pathlib.Path(value)
