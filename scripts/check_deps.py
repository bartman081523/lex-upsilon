#!/usr/bin/env python3
"""Fail if the code imports an external module that requirements.txt does not list.

Why this exists
---------------
`dsl_adapters/blawx_parser.py` imports `yaml`. PyYAML was installed on the
author's machine, so all 564 tests passed locally. In CI there was no PyYAML and
no requirements.txt, so eight tests errored -- and the failure looked like a test
problem, not like a missing declaration.

A dependency that is only declared in someone's site-packages is not declared.
This script reads the imports from the AST (not from a grep, which would also
match comments and docstrings) and compares them against the declared names.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"

# Names that are in the repository, not installed.
LOCAL = {
    "corpus", "examples", "dsl_adapters", "tests", "scripts",
    "lex_upsilon", "lex_describe", "lex_gutachten", "lex_transpiler",
    "reproduce", "update_corpus",
}

# Distribution name -> import name, where they differ.
DIST_TO_IMPORT = {
    "pyyaml": "yaml",
    "pillow": "PIL",
    "beautifulsoup4": "bs4",
    "python-dateutil": "dateutil",
    "scikit-learn": "sklearn",
    "opencv-python": "cv2",
}


def declared() -> dict[str, str]:
    """Return import-name -> the requirement line that declares it."""
    if not REQUIREMENTS.exists():
        return {}
    out: dict[str, str] = {}
    for raw in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        name = re.split(r"[<>=!~\[;\s]", line, maxsplit=1)[0].strip()
        if not name:
            continue
        out[DIST_TO_IMPORT.get(name.lower(), name.replace("-", "_"))] = raw.strip()
    return out


def imported() -> dict[str, set[str]]:
    """Return top-level module name -> files that import it."""
    found: dict[str, set[str]] = {}
    for path in sorted(ROOT.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError as exc:
            print(f"FEHLER  {path.relative_to(ROOT)}: nicht parsebar: {exc}")
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    names = [node.module]
            for name in names:
                top = name.split(".")[0]
                found.setdefault(top, set()).add(str(path.relative_to(ROOT)))
    return found


def main() -> int:
    stdlib = set(sys.stdlib_module_names)
    have = declared()
    used = imported()

    missing = {
        name: files
        for name, files in used.items()
        if name not in stdlib and name not in LOCAL and name not in have
    }

    if not missing:
        external = sorted(n for n in used if n not in stdlib and n not in LOCAL)
        print(f"OK  {len(external)} externe Abhaengigkeit(en), alle deklariert: "
              f"{', '.join(external) if external else '(keine)'}")
        return 0

    print(f"FEHLER  {len(missing)} externe Abhaengigkeit(en) ohne Deklaration "
          f"in requirements.txt:\n")
    for name in sorted(missing):
        print(f"  {name}")
        for f in sorted(missing[name])[:4]:
            print(f"      {f}")
    print("\nTraegt man sie nicht ein, laufen die Tests lokal gruen und in CI rot.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
