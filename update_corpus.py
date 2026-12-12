#!/usr/bin/env python3
"""Update the legal corpus from its public sources.

The pipeline has three stages, and the order matters:

  1. **Fetch** -- download and normalize the primary sources. A fetcher that
     cannot reach its source must fail loudly. A partially updated corpus is
     worse than an old one: it looks current while mixing two states, and every
     report built on it silently inherits the seam.
  2. **Build** -- derive indexes and ledgers from the normalized corpus.
  3. **Compile** -- translate the DSL sources into the `.p2law` modules.

Why this script exists
----------------------
Running the modules by hand in the right order is knowledge that lives in
someone's head. It is also the step where a data update silently breaks
reproducibility: if the lock is not rewritten, the next `--check` fails, and if
it *is* rewritten without looking, the failure was pointless.

So: `--dry-run` shows what would run and what changed, and the lock is only
rewritten when every stage succeeded. Nothing is committed here -- an update is
a change like any other, and it goes through review.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from typing import List, Sequence, Tuple

import reproduce

ROOT = reproduce.ROOT

#: (module, stage, notes). Order within a stage is the dependency order.
PIPELINE: List[Tuple[str, str, str]] = [
    # --- 1. fetch: primary sources ---
    ("corpus.fetch_legal_corpus", "fetch", "GG, UN-Treaties, AEMR"),
    ("corpus.fetch_statutory_sources", "fetch", "statutory instruments (BMJ XML)"),
    ("corpus.fetch_appellate_sources", "fetch", "EMRK, ZPO, BVerfGG, UN-BRK, appellate cases"),
    ("corpus.fetch_caselaw_sources", "fetch", "BVerfG/BGH/EGMR jurisprudence"),
    ("corpus.fetch_eu_corpus", "fetch", "EU secondary law"),
    ("corpus.fetch_un_expanded", "fetch", "UN treaty bodies"),
    ("corpus.fetch_de_social_privacy", "fetch", "SGB, DSGVO-adjacent German statutes"),
    ("corpus.fetch_supplemental_statutes", "fetch", "supplemental statutes"),
    ("corpus.fetch_echr_hudoc", "fetch", "ECtHR HUDOC"),
    ("corpus.fetch_fobbe_corpora", "fetch", "Fobbe corpora (BVerfG/BGH indexes)"),
    ("corpus.fetch_un_brk_de", "fetch", "UN-BRK German translation"),
    ("corpus.fetch_dsl_sources", "fetch", "DSL source texts"),
    # --- 2. build: derived indexes ---
    ("corpus.build_norm_coverage_ledger", "build", "which cited norm has full text"),
    ("corpus.build_bverfg_norm_index", "build", "BVerfG norm index"),
    ("corpus.build_citation_graph", "build", "citation graph"),
    ("corpus.build_authority_profiles", "build", "authority profiles"),
    ("corpus.build_norm_authority", "build", "norm authority"),
    ("corpus.build_error_registry", "build", "error registry"),
    # --- 3. compile: DSL -> p2law ---
    ("corpus.compile_norm_rules", "compile", "norm rules"),
    ("corpus.compile_to_p2law", "compile", "p2law modules"),
]

STAGES = ("fetch", "build", "compile")


def _module_exists(module: str) -> bool:
    return (ROOT / (module.replace(".", "/") + ".py")).is_file()


def _run_stage(stage: str, dry_run: bool) -> Tuple[int, List[str]]:
    """Run every module of one stage; stop at the first failure.

    Stopping is the point. A fetcher that fails and a build that runs anyway
    produces derived data from an incomplete corpus -- internally consistent,
    externally wrong.
    """
    failures = 0
    failed_modules: List[str] = []
    for module, mod_stage, note in PIPELINE:
        if mod_stage != stage:
            continue
        if not _module_exists(module):
            print(f"  SKIP  {module}  (Modul fehlt)")
            continue
        print(f"  RUN   {module}  — {note}")
        if dry_run:
            continue
        before = reproduce.build_lock()
        res = subprocess.run([sys.executable, "-m", module], cwd=str(ROOT))
        after = reproduce.build_lock()
        changed = before["digest"] != after["digest"]
        if res.returncode != 0:
            print(f"  FAIL  {module} (exit {res.returncode}) — Stage {stage} abgebrochen")
            failed_modules.append(module)
            failures += 1
            break
        print(f"  OK    {module}  ({'Korpus geändert' if changed else 'keine Änderung'})")
    return failures, failed_modules


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Korpus aus den öffentlichen Quellen aktualisieren."
    )
    parser.add_argument("--dry-run", action="store_true", help="nur zeigen, nichts schreiben")
    parser.add_argument(
        "--stage",
        choices=(*STAGES, "all"),
        default="all",
        help="nur eine Stage ausführen",
    )
    parser.add_argument(
        "--no-lock",
        action="store_true",
        help="Lock am Ende nicht neu schreiben (für Experimente)",
    )
    args = parser.parse_args(argv)

    stages = STAGES if args.stage == "all" else (args.stage,)

    print(f"Korpus-Update  Wurzel: {ROOT}")
    if args.dry_run:
        print("DRY-RUN — es wird nichts heruntergeladen oder geschrieben\n")

    lock_before = reproduce.build_lock()
    print(f"Lock vorher: {lock_before['file_count']} Dateien, digest {lock_before['digest'][:16]}…\n")

    failures = 0
    started = time.time()
    for stage in stages:
        print(f"--- Stage: {stage} ---")
        n, _ = _run_stage(stage, args.dry_run)
        failures += n
        print()
        if n:
            # Do not continue into later stages after a failure: derived data
            # from a half-updated corpus is worse than no update.
            break

    if args.dry_run:
        print("DRY-RUN beendet.")
        return 0

    if failures:
        print("Update abgebrochen. Der Lock wurde NICHT neu geschrieben:")
        print("  ein halb aktualisierter Korpus würde als aktuell erscheinen.\n")
        print("Nächster Schritt: Ursache beheben, dann erneut ausführen.")
        return 1

    lock_after = reproduce.build_lock()
    changed = lock_before["digest"] != lock_after["digest"]
    print(
        f"Lock nachher: {lock_after['file_count']} Dateien, digest {lock_after['digest'][:16]}…"
        f"  ({'geändert' if changed else 'unverändert'})"
    )

    if not args.no_lock and changed:
        reproduce.cmd_write()
        print("\nDer Lock ist neu geschrieben. Das ist eine bewusste Entscheidung:")
        print("  python3 reproduce.py --check   # bestätigt den neuen Stand")
        print("  git diff corpus/corpus.lock.json")

    print(f"\nFertig in {time.time() - started:.1f}s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
