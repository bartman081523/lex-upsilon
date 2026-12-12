#!/usr/bin/env python3
"""Fail the build if case data reaches a tracked file.

This is the safety net, not the fix. The fix was removing the case from the
source and rewriting the history. A guard is still needed, because the failure
mode is quiet: a helpful test fixture, a pasted report excerpt, a comment that
explains a parser with a real file number. None of that breaks a test.

What it checks
--------------
Every file `git ls-files` reports, against the patterns in
`scripts/privacy_patterns.txt`. Untracked and ignored files are out of scope --
`examples_no_upload/` is *supposed* to contain the case.

Why patterns live in a text file
--------------------------------
So that extending the guard does not require editing code, and so the pattern
list is reviewable on its own. A guard whose rules are buried in a script gets
weakened to make it pass; a guard whose rules are a list gets a new entry.

Exit codes: 0 clean, 1 leak found, 2 the guard could not run.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Pattern, Tuple

ROOT = Path(__file__).resolve().parent.parent
PATTERNS_PATH = ROOT / "scripts" / "privacy_patterns.txt"

#: Files that legitimately mention the guarded terms. Kept deliberately tiny:
#: the pattern list itself, and this script's docstring references.
ALLOWLIST = {
    "scripts/privacy_patterns.txt",
    "scripts/privacy_guard.py",
    ".gitignore",
}

#: Binary or generated files the guard cannot read as text.
SKIP_SUFFIXES = {
    ".zip", ".parquet", ".pdf", ".docx", ".png", ".jpg", ".jpeg", ".gif",
    ".wasm", ".pyc", ".so", ".o", ".a",
}


class Pattern:
    def __init__(self, raw: str) -> None:
        self.raw = raw
        if raw.startswith("path:"):
            self.kind = "path"
            body = raw[5:]
            self.compiled: Pattern[str] = re.compile(body, re.IGNORECASE)
        elif raw.startswith("re:"):
            self.kind = "content-re"
            body = raw[3:]
            self.compiled = re.compile(body, re.IGNORECASE)
        else:
            self.kind = "content"
            self.compiled = re.compile(re.escape(raw), re.IGNORECASE)

    def matches_path(self, rel: str) -> bool:
        return self.kind == "path" and bool(self.compiled.search(rel))

    def find(self, text: str) -> Optional[re.Match]:
        if self.kind == "path":
            return None
        return self.compiled.search(text)


#: Where a checkout may keep its own name list. Git-ignored: the names of a real
#: case must never be committed, and a public denylist of real names would be the
#: very publication the guard exists to prevent.
#:
#: Deliberately *not* inside the case document directory: the intake engine reads
#: every .txt/.md file there as a legal document, and a pattern list is not one.
LOCAL_PATTERNS = ROOT / "private" / "privacy_patterns.local.txt"


def load_patterns(path: Path = PATTERNS_PATH) -> List[Pattern]:
    """Structural patterns plus, if present, the local name list."""
    if not path.is_file():
        raise SystemExit(f"Musterliste fehlt: {path}")
    sources = [path]
    if LOCAL_PATTERNS.is_file() and LOCAL_PATTERNS != path:
        sources.append(LOCAL_PATTERNS)
    patterns: List[Pattern] = []
    for source in sources:
        for line in source.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            patterns.append(Pattern(stripped))
    return patterns


def tracked_files() -> List[str]:
    """Paths git tracks, relative to the repository root."""
    try:
        res = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=str(ROOT),
            capture_output=True,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"git ls-files fehlgeschlagen: {exc}") from exc
    if res.returncode != 0:
        raise SystemExit(
            "git ls-files fehlgeschlagen — läuft der Guard in einem Git-Checkout?\n"
            + res.stderr.decode("utf-8", "replace")[:500]
        )
    return [p for p in res.stdout.decode("utf-8", "replace").split("\0") if p]


def scan(paths: List[str], patterns: List[Pattern]) -> List[Tuple[str, int, str, str]]:
    """(file, line number, pattern, line excerpt) for every hit.

    Paths are tested as well as content, because some findings *are* the path:
    a tracked file under the private case directory is a leak even if its
    contents are innocuous.
    """
    hits: List[Tuple[str, int, str, str]] = []
    for rel in paths:
        if rel in ALLOWLIST:
            continue
        for pattern in patterns:
            if pattern.matches_path(rel):
                hits.append((rel, 0, pattern.raw, f"<Pfad> {rel}"))
                break
        full = ROOT / rel
        if not full.is_file() or full.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            text = full.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"WARNUNG: {rel} nicht lesbar: {exc}", file=sys.stderr)
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for pattern in patterns:
                if pattern.find(line):
                    excerpt = line.strip()
                    if len(excerpt) > 160:
                        excerpt = excerpt[:157] + "…"
                    hits.append((rel, lineno, pattern.raw, excerpt))
    return hits


def main(argv: List[str]) -> int:
    verbose = "--verbose" in argv or "-v" in argv
    try:
        patterns = load_patterns()
        paths = tracked_files()
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 2

    hits = scan(paths, patterns)

    if not hits:
        print(f"OK  {len(paths)} getrackte Dateien, {len(patterns)} Muster, 0 Treffer.")
        return 0

    files = sorted({rel for rel, _, _, _ in hits})
    print(f"LEAK  {len(hits)} Treffer in {len(files)} Dateien\n")
    for rel in files:
        file_hits = [h for h in hits if h[0] == rel]
        print(f"  {rel}  ({len(file_hits)} Treffer)")
        for _, lineno, pattern, excerpt in file_hits[:5 if not verbose else 100]:
            where = rel if lineno == 0 else f"{lineno}:"
            print(f"    {where} [{pattern}] {excerpt}")
        if len(file_hits) > 5 and not verbose:
            print(f"    … und {len(file_hits) - 5} weitere (--verbose für alle)")
    print(
        "\nDiese Dateien gehören nicht in den veröffentlichten Baum.\n"
        "  * Falldaten -> examples_no_upload/ (git-ignoriert)\n"
        "  * Berichte   -> reports/            (git-ignoriert, per LEX_REPORT_DIR)\n"
        "  * Tests      -> synthetische Fixtures in tests/\n"
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
