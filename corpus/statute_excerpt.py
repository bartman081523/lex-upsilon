"""Gesetzestext-Auszuege fuer die Literate-Form der Regelmodule.

Warum Auszuege und nicht Volltext
---------------------------------
Catala und CLEAN stellen den Gesetzestext neben die Regel, damit man beim Lesen
nicht zwischen zwei Dokumenten springen muss. Der Volltext ist dafuer zu lang:
Art. 76 GG hat 1.877 Zeichen, ein Modul mit sechs Stufen kaeme auf ueber 10.000
Zeichen Zitat und waere als Regel nicht mehr lesbar.

Ein Auszug mit klarer Kennzeichnung leistet dasselbe fuer den Lesefluss und
bleibt ehrlich: `[Auszug]` steht im Text, die vollstaendige Fassung liegt im
Korpus und wird ueber die Norm-ID aufgeloest. Wer den ganzen Artikel braucht,
findet ihn dort — nicht in einer abgeschnittenen Kopie, die man fuer vollstaendig
halten koennte.

Determinismus
-------------
Der Auszug wird aus dem Korpus gelesen, nicht aus dem Netz. Gleicher Korpusstand
⇒ gleicher Auszug. Aendert sich der Korpus, aendert sich der Digest der Module —
das ist gewollt: der Text ist Teil der Regel.
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any, Dict, Optional, Tuple

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ROOT_DIR))

MAX_EXCERPT_CHARS = 190

_CACHE: Optional[Dict[str, Dict[str, str]]] = None


def _corpus() -> Dict[str, Dict[str, str]]:
    global _CACHE
    if _CACHE is None:
        from corpus.loader import build_full_legal_context  # local: heavy import

        context = build_full_legal_context()
        _CACHE = context["articles_by_id"]
    return _CACHE


def _citation_ref(norm_id: str) -> str:
    """`GG_Art_76` -> `Art. 76 GG`; `VWVFG_Sec_35` -> `§ 35 VwVfG`."""
    families = {
        "BVERFGG": "BVerfGG",
        "VWVFG": "VwVfG",
        "VWGO": "VwGO",
        "BGB_FAM": "BGB",
        "FAMFG": "FamFG",
        "DSGVO": "DSGVO",
        "EU_AI_ACT": "AI Act",
        "EMRK": "EMRK",
        "GRCH": "GRCh",
        "AEUV": "AEUV",
        "EUV": "EUV",
        "SGB_VIII": "SGB VIII",
        "SGB_II": "SGB II",
        "SGB_X": "SGB X",
        "SGB_IX": "SGB IX",
        "SGB_I": "SGB I",
        "SGB_III": "SGB III",
        "SGB_IV": "SGB IV",
        "SGB_V": "SGB V",
        "SGB_VI": "SGB VI",
        "SGB_VII": "SGB VII",
        "SGB_XI": "SGB XI",
        "SGB_XII": "SGB XII",
        "AO": "AO",
        "STPO": "StPO",
        "BGG": "BGG",
        "CRC": "CRC",
        "CRPD": "UN-BRK",
        "CRPD_DE": "UN-BRK",
        "UN_CHARTER": "UN-Charta",
        "UDHR": "AEMR",
        "ICCPR": "IPbpR",
        "ICESCR": "IPwskR",
        "GG": "GG",
    }
    if "_Art_" in norm_id:
        family, _, number = norm_id.partition("_Art_")
        name = families.get(family, family)
        return f"Art. {number} {name}".strip()
    if "_Sec_" in norm_id:
        family, _, number = norm_id.partition("_Sec_")
        name = families.get(family, family)
        return f"§ {number} {name}".strip()
    return norm_id


def _shorten(text: str, limit: int = MAX_EXCERPT_CHARS) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    # An der letzten Satz- oder Wortgrenze schneiden, nie mitten im Wort.
    for marker in (". ", "; ", ", "):
        pos = cut.rfind(marker)
        if pos > limit * 0.5:
            return cut[: pos + 1].rstrip() + " …"
    pos = cut.rfind(" ")
    return (cut[:pos] if pos > 0 else cut).rstrip() + " …"


def _text_of(entry: Dict[str, Any]) -> Tuple[str, str]:
    """(text, language) aus einem Korpus-Eintrag, oder ("", "").

    Der Korpus kennt vier Textfelder, weil vier Fetcher ihn schreiben:

        text        aeltere Exporte und die UN-Fetcher (sprachneutral)
        text_de     BMJ-XML und die EU-XHTML-Quellen
        text_en     UN-Vertraege in englischer Fassung
        content_en  open-treaties (UN-Charta, CRC, ICCPR, CRPD, ICESCR, UDHR)
        content_de  deutschsprachige open-treaties-Fassungen

    Fruehere Fassungen lasen nur `text` und liessen 8110 Normen liegen; eine
    spaetere nur `text`/`text_de`/`text_en` und liess weitere 329 liegen. Der
    Fehler war beide Male derselbe: ein Feldname wurde fuer das Ganze gehalten.
    """
    for field, language in (
        ("text", ""),
        ("text_de", "de"),
        ("text_en", "en"),
        ("content_de", "de"),
        ("content_en", "en"),
        # Die EU-Vertrags-XHTML-Quelle legt den Fliesstext in `title_de` ab und
        # laesst `text_de` leer. Nur als letzter Ausweg: bei BMJ-XML ist
        # `title_de` eine Ueberschrift ("Ziele der Arbeitsfoerderung") und waere
        # als Zitat falsch. Deshalb erst nach allen echten Textfeldern.
        ("title_de", "de"),
        ("title_en", "en"),
    ):
        value = entry.get(field)
        if isinstance(value, str) and value.strip():
            return value, language
    return "", ""


def excerpt(norm_id: str) -> Optional[Tuple[str, str]]:
    """(ref, text) fuer einen Gesetzestext-Auszug, oder None wenn unbekannt.

    None ist ein gueltiges Ergebnis: eine Norm, die der Korpus nicht kennt, wird
    nicht zitiert. Ein erfundenes Zitat waere schlimmer als ein fehlendes.
    Ist der einzige vorhandene Text englisch, wird das im Auszug gesagt — ein
    englisches Zitat als deutschen Gesetzestext auszugeben waere eine Luege.
    """
    entry = _corpus().get(norm_id)
    if not entry:
        return None
    text, language = _text_of(entry)
    if not text.strip():
        return None
    marker = "[Auszug, engl.] " if language == "en" else "[Auszug] "
    return _citation_ref(norm_id), marker + _shorten(text)


def volltext(norm_id: str) -> Optional[str]:
    """Der **ungekuerzte** Normtext aus dem Korpus, oder None.

    Diese Funktion existiert, weil `excerpt()` eine Lesefluss-Entscheidung ist
    (190 Zeichen, siehe Modul-Docstring) und keine Aussage ueber die
    Vollstaendigkeit des Textes. Wer pruefen will, ob eine Regelstufe im
    Gesetzestext verankert ist, darf nicht gegen ein Zitat messen, das er
    selbst abgeschnitten hat: 44 von 282 Stufen trugen ihren Beleg jenseits
    der 190-Zeichen-Grenze und sahen dadurch unbelegt aus.

    Kein Marker, keine Kuerzung — der Text, wie er im Korpus steht.
    """
    entry = _corpus().get(norm_id)
    if not entry:
        return None
    text, _ = _text_of(entry)
    return text if text.strip() else None
