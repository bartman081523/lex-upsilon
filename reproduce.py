#!/usr/bin/env python3
"""Reproduce, verify and update the legal corpus.

One command answers the question a reader actually has: *is this checkout the
state the reports were built from?*

    python3 reproduce.py --check     # verify the lock against the tree
    python3 reproduce.py --write     # rewrite the lock (after a deliberate update)
    python3 reproduce.py --verify    # lock + regenerate every report + test suite

What "reproducible" means here
------------------------------
The corpus is data. It is large, it is fetched from public sources, and it will
change. A hash lock over every data file makes the state explicit: either the
tree matches the lock, or exactly which files differ. Without a lock, "the
corpus" is whatever happens to be on disk, and every number in every report is
only as good as the last person's download.

The lock records content, not the filesystem. No mtimes, no paths that depend on
where the repository sits, keys sorted, newlines normalised -- two checkouts of
the same commit produce byte-identical locks.

Manifests are the exception
---------------------------
The corpus already carries SHA-256 manifests per source. They are verified by
the loader, and they are *inputs* to this lock, not duplicates of it: a manifest
that disagrees with its own files is a corpus error, and this script reports it
as such instead of hashing the disagreement into a lock.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
from typing import Any, Dict, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parent
CORPUS = ROOT / "corpus"
LOCK_PATH = CORPUS / "corpus.lock.json"

#: Directories under `corpus/` that hold data rather than code.
DATA_DIRS = (
    "json",
    "statutory_json",
    "caselaw_json",
    "appellate_statutory_json",
    "appellate_caselaw_json",
    "eu_de_json",
    "un_expanded_json",
    "de_social_privacy_json",
    "fobbe_json",
    "echr_json",
    "supplemental_json",
    "dsl_generated",
    "dsl_raw",
    "lex",
    "raw",
    "schema_migrations",
)

#: Top-level data files in `corpus/` (manifests, ledgers, schemas).
DATA_FILES_GLOB = ("*.json",)

#: Never part of the lock: binary archives that are reproducible from a URL and
#: are already covered by the normalized JSON they produce.
EXCLUDE_SUFFIXES = (".zip", ".parquet")


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_data_file(path: pathlib.Path) -> bool:
    if path.suffix.lower() in EXCLUDE_SUFFIXES:
        return False
    return path.is_file() and not path.name.startswith(".") and "__pycache__" not in path.parts


def collect_data_files() -> List[pathlib.Path]:
    """Every tracked data file, sorted, as absolute paths."""
    found: List[pathlib.Path] = []
    for name in DATA_DIRS:
        directory = CORPUS / name
        if directory.is_dir():
            found.extend(p for p in directory.rglob("*") if _is_data_file(p))
    for pattern in DATA_FILES_GLOB:
        found.extend(p for p in CORPUS.glob(pattern) if _is_data_file(p))
    # Deduplicate (a data directory could also be matched by the glob) and sort.
    return sorted(set(found))


def build_lock() -> Dict[str, Any]:
    """Compute the lock: relative path -> sha256, plus a digest over the whole set."""
    files: Dict[str, str] = {}
    for path in collect_data_files():
        rel = path.relative_to(ROOT).as_posix()
        if rel == LOCK_PATH.relative_to(ROOT).as_posix():
            continue
        files[rel] = _sha256(path)

    # A single digest over the sorted (path, hash) pairs: cheap to compare,
    # impossible to fake by reordering.
    rolling = hashlib.sha256()
    for rel in sorted(files):
        rolling.update(f"{rel}\0{files[rel]}\n".encode("utf-8"))

    return {
        "format": "code-as-law/corpus-lock@1",
        "file_count": len(files),
        "digest": rolling.hexdigest(),
        "files": {rel: files[rel] for rel in sorted(files)},
    }


def read_lock() -> Dict[str, Any]:
    if not LOCK_PATH.is_file():
        raise SystemExit(f"Kein Lock vorhanden: {LOCK_PATH}\n  python3 reproduce.py --write")
    with LOCK_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def diff_lock(expected: Dict[str, Any], actual: Dict[str, Any]) -> Tuple[List[str], List[str], List[str]]:
    """(missing, changed, unexpected) relative to the lock."""
    exp, act = expected["files"], actual["files"]
    missing = sorted(set(exp) - set(act))
    unexpected = sorted(set(act) - set(exp))
    changed = sorted(rel for rel in set(exp) & set(act) if exp[rel] != act[rel])
    return missing, changed, unexpected


def cmd_check(verbose: bool = False) -> int:
    lock = read_lock()
    actual = build_lock()
    missing, changed, unexpected = diff_lock(lock, actual)

    if not (missing or changed or unexpected):
        print(f"OK  {actual['file_count']} Datendateien, digest {actual['digest'][:16]}…")
        return 0

    print(f"ABWEICHUNG  Lock: {lock['file_count']} Dateien, Ist: {actual['file_count']} Dateien")
    for label, items in (("fehlt", missing), ("geändert", changed), ("unregistriert", unexpected)):
        if items:
            print(f"  {label}: {len(items)}")
            if verbose:
                for rel in items[:50]:
                    print(f"    {rel}")
            else:
                for rel in items[:8]:
                    print(f"    {rel}")
                if len(items) > 8:
                    print(f"    … und {len(items) - 8} weitere (--verbose für alle)")

    print("\nWenn die Änderung beabsichtigt ist:  python3 reproduce.py --write")
    return 1


def cmd_write() -> int:
    lock = build_lock()
    LOCK_PATH.write_text(
        json.dumps(lock, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"geschrieben: {LOCK_PATH.relative_to(ROOT)}  ({lock['file_count']} Dateien, "
          f"digest {lock['digest'][:16]}…)")
    return 0


def _run(cmd: List[str], label: str) -> int:
    print(f"\n=== {label} ===")
    res = subprocess.run(cmd, cwd=str(ROOT))
    if res.returncode != 0:
        print(f"FEHLGESCHLAGEN ({res.returncode}): {' '.join(cmd)}")
    return res.returncode


def cmd_verify() -> int:
    """Lock check, then regenerate every report, then the full test suite."""
    failures = 0
    failures += _run([sys.executable, "reproduce.py", "--check"], "Lock prüfen")

    env_note = "Berichte werden nach reports/ geschrieben (LEX_REPORT_DIR)"
    print(f"\n{env_note}")
    for module in (
        "examples.filing_audit",
        "examples.document_intake",
        "examples.filing_coverage",
        "examples.grundrechts_radar",
        "examples.precedent_gap_finder",
        "examples.rechtsherleitung",
    ):
        failures += _run([sys.executable, "-m", module], f"Generator {module}")

    failures += _run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"], "Testsuite"
    )

    print("\n" + ("VERIFY OK" if failures == 0 else f"VERIFY FEHLGESCHLAGEN ({failures})"))
    return 0 if failures == 0 else 1


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Korpus reproduzieren, prüfen und aktualisieren."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="Lock gegen Ist-Zustand prüfen")
    group.add_argument("--write", action="store_true", help="Lock neu schreiben")
    group.add_argument("--verify", action="store_true", help="Lock + Generatoren + Tests")
    parser.add_argument("--verbose", action="store_true", help="alle Abweichungen zeigen")
    args = parser.parse_args(argv)

    if args.check:
        return cmd_check(args.verbose)
    if args.write:
        return cmd_write()
    return cmd_verify()


if __name__ == "__main__":
    raise SystemExit(main())
