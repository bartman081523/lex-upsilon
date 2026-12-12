"""
CLI: gibt ein `.p2law`-Modul in deutscher Prosa aus.

    python3 -m examples.describe_module corpus/lex/rechtsherleitung_umgangsrecht.p2law
    python3 -m examples.describe_module --all corpus/lex
    python3 -m examples.describe_module --all --out docs/beschreibungen

Die Ausgabe wird aus dem AST erzeugt (`lex_describe.describe`), nicht aus einer
handgeschriebenen Vorlage. Sie ist deterministisch: zweimal aufgerufen, gleiche
Bytes — deshalb lässt sie sich in die Doku einchecken und per Diff prüfen.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from lex_describe import describe_file  # noqa: E402

# Text-Registries enthalten keine Regeln; ihre "Module" sind Artikel-Listen. Sie
# mitzubeschreiben waere eine Liste von Artikeltiteln, keine Beschreibung.
#
# Die Liste der Regelmodule wird *abgeleitet*, nicht gepflegt: eine handgepflegte
# Liste waere eine zweite Wahrheit neben dem Verzeichnis und wuerde bei jedem
# neuen Modul still veralten.
REGISTRY_MODULES = frozenset({
    "complete_norm_index",
    "full_norm_registry",
    "statutory_norm_registry",
    "caselaw_norm_registry",
})


# `corpus/lex/upstream/` enthaelt Adapter-Fixtures aus fremden Dialekten (Blawx,
# AKN, Rego). Sie sind Testmaterial fuer die Adapter, keine Regelmodule dieses
# Projekts — sie zu beschreiben waere eine Beschreibung fremder Syntax.
def regel_module(lex_dir: pathlib.Path) -> list:
    """Unsere `.p2law`-Regelmodule: ohne Text-Registries, ohne upstream-Fixtures."""
    found = []
    for path in sorted(lex_dir.rglob("*.p2law")):
        if "upstream" in path.parts:
            continue
        if path.stem in REGISTRY_MODULES:
            continue
        found.append(path)
    return found


def describe_all(lex_dir: pathlib.Path, lang: str = "de") -> dict:
    out = {}
    for path in regel_module(lex_dir):
        rel = path.relative_to(lex_dir).with_suffix("")
        out[str(rel)] = describe_file(str(path), lang=lang)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", help="Eine .p2law-Datei")
    parser.add_argument("--all", action="store_true", help="Alle Regel-Module")
    parser.add_argument("--lang", default="de", choices=("de", "en"))
    parser.add_argument("--out", help="Verzeichnis für eine .md-Datei je Modul")
    args = parser.parse_args()

    if args.all:
        texts = describe_all(ROOT_DIR / "corpus" / "lex", lang=args.lang)
        if args.out:
            target = pathlib.Path(args.out)
            target.mkdir(parents=True, exist_ok=True)
            for slug, text in texts.items():
                (target / f"{slug}.md").write_text(text, encoding="utf-8")
            print(f"{len(texts)} Beschreibungen nach {target}")
        else:
            for slug, text in texts.items():
                print(f"\n{'=' * 70}\n{slug}\n{'=' * 70}\n{text}")
        return

    if not args.path:
        parser.error("Pfad angeben oder --all verwenden")
    print(describe_file(args.path, lang=args.lang), end="")


if __name__ == "__main__":
    main()
