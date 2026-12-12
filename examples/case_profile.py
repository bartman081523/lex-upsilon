"""Case profiles: the case is data, the method is code.

Why this module exists
----------------------
The coverage and audit engines are general: they answer "does this filing argue
this point, and where is the gap?". The *points* themselves -- twelve concrete
defects of one specific Beschluss -- are not general. They are the case.

Keeping them in a Python list worked for one case and made the repository
unpublishable: a public checkout would have carried a family's file numbers,
the child's name and the guardian's address as source code. A profile file
separates the two without weakening either: the engine keeps its rules, the
case keeps its facts, and a checkout without the private profile simply has no
case to run.

Resolution order
----------------
`load_profile()` looks for `<PROFILE_DIR>/<name>.json`. `PROFILE_DIR` comes from
`LEX_PROFILE_DIR` when set, otherwise from the tracked example directory
`examples/profiles/` and then from the private case directory
`examples_no_upload/profiles/`. A profile that carries real personal data
belongs in the latter; only synthetic examples are tracked.
"""

from __future__ import annotations

import json
import os
import pathlib
from typing import Any, Dict, List, Optional

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent

#: Tracked, synthetic profiles. Safe to publish.
PROFILE_DIR = pathlib.Path(
    os.environ.get("LEX_PROFILE_DIR", str(ROOT_DIR / "examples" / "profiles"))
)

#: Private case data (git-ignored). Never published.
CASE_DIR = pathlib.Path(
    os.environ.get("LEX_CASE_DIR", str(ROOT_DIR / "examples_no_upload"))
)

#: Name used when a checkout has no case profile (public clone).
SYNTHETIC_PROFILE = "beispiel_umgangsrecht"


def resolve_default_profile() -> str:
    """Which profile this checkout means by "the case".

    Precedence: an explicit `LEX_CASE_PROFILE`, then a private case profile if
    one exists, then the tracked synthetic example. The order matters: a working
    directory that holds the real case must analyse the real case, while a public
    clone falls back to the synthetic profile instead of failing. Naming the
    fallback here keeps that decision in one place instead of scattering
    `try/except LookupError` through the engines.
    """
    explicit = os.environ.get("LEX_CASE_PROFILE")
    if explicit:
        return explicit
    private = CASE_DIR / "profiles"
    if private.is_dir():
        names = sorted(p.stem for p in private.glob("*.json"))
        # One private case profile is unambiguous; several would be a guess, so
        # the caller is expected to set LEX_CASE_PROFILE instead.
        if len(names) == 1:
            return names[0]
    return SYNTHETIC_PROFILE

_SEARCH_DIRS = (PROFILE_DIR, CASE_DIR / "profiles")


class ProfileNotFound(LookupError):
    """Raised when a requested profile does not exist in any search directory."""


def profile_search_dirs() -> List[pathlib.Path]:
    """Directories searched for profiles, in priority order."""
    dirs = [PROFILE_DIR]
    private = CASE_DIR / "profiles"
    if private != PROFILE_DIR:
        dirs.append(private)
    return dirs


def available_profiles() -> List[str]:
    """Profile names visible to this checkout, deduplicated and sorted."""
    seen: Dict[str, pathlib.Path] = {}
    for directory in profile_search_dirs():
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            seen.setdefault(path.stem, path)
    return sorted(seen)


def profile_path(name: str) -> pathlib.Path:
    """Resolve a profile name to its file, or raise `ProfileNotFound`."""
    for directory in profile_search_dirs():
        candidate = directory / f"{name}.json"
        if candidate.is_file():
            return candidate
    raise ProfileNotFound(
        f"Profil {name!r} nicht gefunden; gesucht in: "
        + ", ".join(str(d) for d in profile_search_dirs())
    )


def load_profile(name: Optional[str] = None) -> Dict[str, Any]:
    """Load a profile, validating the fields the engines rely on.

    Validation is deliberately narrow: it rejects a profile that would make an
    engine silently produce a meaningless number (no gaps, a gap without an id)
    and leaves everything else to the caller.
    """
    resolved = name or resolve_default_profile()
    with profile_path(resolved).open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    gaps = data.get("gaps")
    if not isinstance(gaps, list) or not gaps:
        raise ValueError(f"Profil {resolved!r} enthält keine 'gaps'")
    ids = [gap.get("id") for gap in gaps]
    if any(not isinstance(gid, str) or not gid for gid in ids):
        raise ValueError(f"Profil {resolved!r}: jeder Gap braucht eine nicht-leere 'id'")
    duplicates = sorted({gid for gid in ids if ids.count(gid) > 1})
    if duplicates:
        raise ValueError(f"Profil {resolved!r}: doppelte Gap-IDs {duplicates}")

    data.setdefault("id", resolved)
    data.setdefault("case", {})
    data.setdefault("filings", {})
    return data


def case_data_present() -> bool:
    """Whether private filing documents exist in this checkout.

    Tests that assert on a specific real case call this and skip when it is
    false, so a public clone runs the engine tests and honestly reports the
    case tests as skipped instead of failing.
    """
    if not CASE_DIR.is_dir():
        return False
    return any(
        p.suffix.lower() in (".md", ".txt")
        for p in CASE_DIR.iterdir()
        if p.is_file()
    )


def default_filing_prefixes() -> Dict[str, str]:
    """Marker prefixes used when a profile does not name its filings.

    These are structural, not personal: they describe what a document *is*
    ("Beschwerdeschrift", "Ergänzungsschriftsatz"), which is what the audit has
    to tell apart. A profile may override every entry.
    """
    return {
        "beschwerde": "nur Fax Beschwerdeschrift",
        "olg_paket": "OLG",
        "ergaenzung": "nur Fax Ergänzungsschriftsatz",
        "zweiter": "Zweiter Ergänzungsschriftsatz",
    }
