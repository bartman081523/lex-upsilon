"""Gutachtenstil: aus einem Regelmodul und einem Sachverhalt ein deutsches Gutachten.

Warum schrittweise ausgeführt und nicht aus dem Bericht abgeschrieben
--------------------------------------------------------------------
Ein Gutachten im deutschen Stil hat drei Teile je Prüfungsstufe:

    Obersatz        die Norm, aus der die Voraussetzung folgt
    Subsumtion      ob der Sachverhalt die Voraussetzung erfüllt
    Ergebnis        trägt die Stufe, oder bricht die Prüfung ab

Diese drei Teile lassen sich nicht aus dem AST allein schreiben: ob die Stufe
trägt, entscheidet der Lauf. Also wird die Pipeline schrittweise ausgeführt —
erst `pipeline[:1]`, dann `[:2]` und so fort. Der erste Durchlauf, der mit
`BOTTOM` endet, ist die Stelle, an der das Gutachten abbricht. Alles davor ist
getragen.

Warum nicht instrumentiert
--------------------------
Man könnte `evaluate()` um ein Protokoll erweitern. Das würde den Kern der
Ausführung veraendern, um eine Ausgabe zu erzeugen — die falsche Richtung. Der
Praefix-Lauf kostet bei zehn Modulen zehn Ausführungen eines deterministischen
Programms und laesst `evaluate()` unangetastet.

Grenze
------
Das Gutachten sagt, welche Voraussetzung fehlt. Es sagt nicht, wie der Fall
rechtlich zu entscheiden ist — dafuer braucht es die Abwaegung, und die ist keine
Wenn-Dann-Kette.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Optional, Tuple

import lex_describe as ld
import lex_upsilon as lu


@dataclasses.dataclass(frozen=True)
class StageOutcome:
    index: int
    name: str
    stage: Optional[int]
    stage_name: str
    passed: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None

    @property
    def verdict(self) -> str:
        return "traegt" if self.passed else "traegt nicht"


@dataclasses.dataclass(frozen=True)
class Gutachten:
    construct: str
    stages: Tuple[StageOutcome, ...]
    stopped_at: Optional[int]

    @property
    def is_complete(self) -> bool:
        """Alle Stufen getragen: die Voraussetzungen liegen vor.

        Das ist ausdruecklich *nicht* dasselbe wie "rechtmaessig". Es heisst:
        keine der geprueften Voraussetzungen fehlt.
        """
        return self.stopped_at is None

    @property
    def first_failure(self) -> Optional[StageOutcome]:
        for outcome in self.stages:
            if not outcome.passed:
                return outcome
        return None


def _split_error(text: str) -> Tuple[Optional[str], Optional[str]]:
    """`BOTTOM(CODE: message)` -> ('CODE', 'message')."""
    body = text.strip()
    if body.startswith("BOTTOM(") and body.endswith(")"):
        body = body[len("BOTTOM(") : -1]
    if ":" in body:
        code, _, message = body.partition(":")
        return code.strip(), message.strip() or None
    return body.strip() or None, None


def load_asks(schema_path: Optional[str] = None) -> Dict[str, Dict[str, str]]:
    """`stage_name -> {ask, norm}` aus dem Norm-Regel-Schema.

    Die Norm gehoert in den Obersatz: ein Obersatz ohne Norm ist keiner. Beides
    steht im Schema, nicht im generierten Modul — das Modul traegt nur den
    Vollzugsapparat.
    """
    import json
    import os

    if schema_path is None:
        root = os.path.dirname(os.path.abspath(__file__))
        schema_path = os.path.join(root, "corpus", "norm_rule_schema.json")
    if not os.path.exists(schema_path):
        return {}
    with open(schema_path, "r", encoding="utf-8") as fh:
        schema = json.load(fh)
    asks: Dict[str, Dict[str, str]] = {}
    for spec in schema.get("modules", {}).values():
        for stage in spec.get("stages", []):
            if stage.get("ask"):
                asks[stage["name"]] = {"ask": stage["ask"], "norm": stage.get("norm", "")}
    return asks


def run_gutachten(
    ast: lu.ConstructDecl,
    context: Dict[str, Any],
) -> Gutachten:
    """Execute the pipeline step by step and record which stage carries.

    Deterministic: same AST, same context ⇒ same report. The AST is not mutated;
    each run gets a copy with a truncated pipeline.
    """
    by_name = {m.name: m for m in ast.modules}
    outcomes: List[StageOutcome] = []
    stopped_at: Optional[int] = None

    for index, name in enumerate(ast.pipeline, start=1):
        if stopped_at is not None:
            module = by_name.get(name)
            stage = module.stage if module else None
            outcomes.append(
                StageOutcome(
                    index=index,
                    name=name,
                    stage=stage,
                    stage_name="nicht geprüft",
                    passed=False,
                    error_code="NICHT_GEPRUEFT",
                    error_message="Die Prüfung endete bei einer früheren Stufe",
                )
            )
            continue

        truncated = dataclasses.replace(ast, pipeline=ast.pipeline[:index])
        module = by_name.get(name)
        stage = module.stage if module else None
        try:
            lu.evaluate(truncated, context)
        except lu.EvaluationError as exc:
            code, message = _split_error(str(exc))
            outcomes.append(
                StageOutcome(
                    index=index,
                    name=name,
                    stage=stage,
                    stage_name=ld.stage_label(ast.name, module) if module else "unbekannt",
                    passed=False,
                    error_code=code,
                    error_message=message,
                )
            )
            stopped_at = index
            continue

        outcomes.append(
            StageOutcome(
                index=index,
                name=name,
                stage=stage,
                stage_name=ld.stage_label(ast.name, module) if module else "unbekannt",
                passed=True,
            )
        )

    return Gutachten(construct=ast.name, stages=tuple(outcomes), stopped_at=stopped_at)


def _fassungshinweis(context: Dict[str, Any]) -> List[str]:
    """Zeilen zur geprueften Gesetzesfassung, oder leer.

    Der Hinweis wird aus `context["fassung"]` gelesen, wenn der Aufrufer ihn
    setzt — Form:

        {"instrumente": [{"instrument": "GG", "fassungsstand": "2025-03-22",
                          "entscheidung": "2022-11-15",
                          "befund": "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG"}]}

    Das ist derselbe Befund, den `corpus/fassungspruefung.py` liefert. Hier
    wird er nur gedruckt: ein Gutachten, das eine Fassung prueft, die es zum
    Entscheidungszeitpunkt nicht gab, muss das sagen — sonst liest sich die
    Ausgabe wie eine Pruefung gegen den damals geltenden Text.

    Fehlt der Schluessel, entsteht keine Zeile. Kein Hinweis ist besser als
    ein erfundener Fassungsstand.
    """
    eintraege = (context.get("fassung") or {}).get("instrumente") or []
    abweichend = [
        e for e in eintraege
        if e.get("befund") == "FASSUNG_JUENGER_ALS_ENTSCHEIDUNG"
    ]
    if not abweichend:
        return []
    zeilen = [
        "> [!WARNING]",
        "> **Geprueft wird gegen die aktuelle Fassung, nicht gegen die "
        "damals geltende.**",
    ]
    for e in abweichend:
        zeilen.append(
            f"> - `{e.get('instrument')}`: Fassungsstand "
            f"{e.get('fassungsstand')}, Entscheidung {e.get('entscheidung')} "
            f"— Abstand {e.get('abstand_tage', '?')} Tage."
        )
    zeilen.append(
        "> Welche Norm sich geaendert hat, sagt der Fassungsstand nicht; er "
        "gilt fuer das ganze Instrument."
    )
    return zeilen


def render_gutachten(
    ast: lu.ConstructDecl,
    gutachten: Gutachten,
    context: Dict[str, Any],
    registry: Optional[Dict[str, Any]] = None,
    lang: str = "de",
) -> str:
    """Render the report in German Gutachtenstil, derived from the AST and the run."""
    registry = registry if registry is not None else ld.load_error_texts()
    asks = load_asks()
    by_name = {m.name: m for m in ast.modules}
    lines: List[str] = []

    lines.append(f"# Gutachten: {ast.name}")
    lines.append("")
    lines.append(f"Fassung `{ast.version}`, Epoche {ast.epoch}.")
    lines.append("")
    # Welche Gesetzesfassung geprueft wurde, ist bei einem Gutachten keine
    # Nebensache: der Korpus fuehrt je Instrument **eine** Fassung, naemlich
    # die aktuelle. Wer gegen eine Entscheidung von 2016 prueft, prueft gegen
    # den Text von heute. Das steht hier, weil es sonst nirgends steht —
    # und weil ein Gutachten, das seine Fassung verschweigt, mehr behauptet,
    # als es weiss.
    for zeile in _fassungshinweis(context):
        lines.append(zeile)
    if _fassungshinweis(context):
        lines.append("")

    if ast.laws:
        lines.append("## Obersatz")
        lines.append("")
        lines.append(
            "Geprüft wird, ob die Voraussetzungen der folgenden Normen vorliegen. "
            "Die zitierten Texte sind Auszüge; die vollständige Fassung steht im Korpus."
        )
        lines.append("")
        for law in ast.laws:
            lines.append(f"- **{law.ref}** — {law.text}")
        lines.append("")

    evidence = context.get("evidence", {})
    if evidence:
        lines.append("## Sachverhalt (Nachweise)")
        lines.append("")
        lines.append("Dem Lauf wurden folgende Tatsachen als Nachweis übergeben:")
        lines.append("")
        for key in sorted(evidence):
            lines.append(f"- `{key}`: {_format_value(evidence[key])}")
        lines.append("")

    lines.append("## Prüfung")
    lines.append("")
    ungeprueft: List[StageOutcome] = []
    for outcome in gutachten.stages:
        # Eine Stufe nach dem Abbruch wurde nicht geprueft. Sie als "traegt nicht"
        # zu drucken waere eine falsche Aussage: geprueft wurde nichts, und das
        # Ergebnis ist offen — nicht negativ. Sie wird darum nur benannt.
        if outcome.error_code == "NICHT_GEPRUEFT":
            ungeprueft.append(outcome)
            continue
        module = by_name.get(outcome.name)
        lines.append(f"### Schritt {outcome.index}: {outcome.stage_name} (Modul `{outcome.name}`)")
        lines.append("")
        if module is not None:
            ask = _module_ask(module, registry, lang, asks)
            if ask:
                lines.append(f"*Obersatz.* {ask}")
                lines.append("")
        lines.append(f"*Subsumtion.* Das Merkmal {outcome.verdict}.")
        if not outcome.passed:
            text = _error_text(outcome.error_code, outcome.error_message, registry, lang)
            lines.append("")
            lines.append(f"*Ergebnis.* Die Prüfung endet: **{outcome.error_code}** — {text}")
        lines.append("")

    if ungeprueft:
        lines.append("### Nicht geprüft")
        lines.append("")
        lines.append(
            "Die folgenden Stufen wurden wegen des Abbruchs nicht mehr erreicht. "
            "Ihr Ergebnis ist **offen**, nicht negativ:"
        )
        lines.append("")
        for outcome in ungeprueft:
            lines.append(f"- Schritt {outcome.index}: `{outcome.name}`")
        lines.append("")

    lines.append("## Ergebnis")
    lines.append("")
    if gutachten.is_complete:
        lines.append(
            "Alle geprüften Voraussetzungen liegen vor. Das bedeutet: **keine der "
            "geprüften Stufen ist verletzt** — nicht, dass das Ergebnis rechtmäßig ist. "
            "Die materielle Abwägung ist nicht Teil dieses Prüfpfads."
        )
    else:
        failure = gutachten.first_failure
        assert failure is not None
        text = _error_text(failure.error_code, failure.error_message, registry, lang)
        lines.append(
            f"Die Prüfung endet bei Schritt {failure.index} "
            f"({failure.stage_name}, Modul `{failure.name}`). "
            f"Fehlende Voraussetzung: **{failure.error_code}** — {text}"
        )
        lines.append("")
        lines.append(
            "Damit ist genau eine Voraussetzung benannt, die für ein anderes Ergebnis "
            "erfüllt sein müsste. Ob sie erfüllt werden *kann*, ist eine Tatsachenfrage "
            "und nicht aus der Regel ableitbar."
        )
    lines.append("")
    lines.append("## Grenze")
    lines.append("")
    lines.append(
        "Dieses Gutachten ist aus den Regeln des Moduls erzeugt, nicht aus einer "
        "Vorlage. Es prüft Voraussetzungen; es ersetzt keine Rechtsauslegung und "
        "keine Beweiswürdigung."
    )
    return "\n".join(lines).rstrip() + "\n"


def _citation_label(norm_id: str) -> str:
    """`GG_Art_76` -> `Art. 76 GG`, `VWVFG_Sec_39` -> `§ 39 VwVfG`.

    Delegiert an `corpus.statute_excerpt`, damit Zitat und Anker im Modul
    dieselbe Schreibweise tragen. Faellt der Import aus, bleibt die Norm-ID
    stehen — haesslich, aber nicht falsch.
    """
    if not norm_id:
        return ""
    try:
        from corpus.statute_excerpt import _citation_ref

        return _citation_ref(norm_id)
    except Exception:  # pragma: no cover - Korpus nicht verfuegbar
        return norm_id


def _format_value(value: Any) -> str:
    if isinstance(value, bool):
        return "ja" if value else "nein"
    if value is None:
        return "nicht angegeben"
    return f"`{value}`" if isinstance(value, str) else str(value)


def _module_ask(
    module: lu.ModuleDecl,
    registry: Dict[str, Any],
    lang: str,
    asks: Optional[Dict[str, Dict[str, str]]] = None,
) -> Optional[str]:
    """Der Obersatz einer Stufe: die Voraussetzung, positiv formuliert.

    Der Fehlertext im Modul ist negativ formuliert („Begruendung fehlt") — er
    beschreibt den Mangel. Ihn als Obersatz zu drucken ergaebe den absurden Satz
    „Vorausgesetzt ist: Art. 1 Abs. 1 GG verletzt". Der Obersatz kommt deshalb aus
    dem Schema (`ask`), das genau dafuer existiert; der Fehlertext erscheint erst
    im *Ergebnis*.

    Fehlt die `ask`-Angabe (handgeschriebenes Modul), bleibt der Obersatz leer.
    Ein leerer Obersatz ist besser als ein falscher.
    """
    has_guard = any(
        isinstance(stmt, lu.RequireStmt) and stmt.error is not None for stmt in module.body
    )
    if not has_guard:
        return None
    entry = (asks or {}).get(module.name)
    if not entry:
        return None
    # Der Obersatz ist ein eigener Satz mit Normzitat. `ask` ist als Aussage
    # formuliert („Der Verwaltungsakt ist hinreichend bestimmt"), nicht als
    # Nebensatz — ein „Vorausgesetzt ist, dass …" davor ergaebe falsche Wortstellung.
    ref = _citation_label(entry.get("norm", ""))
    ask = entry["ask"]
    if ref:
        return f"{ask} ({ref})."
    return f"{ask}."



def _error_text(
    code: Optional[str],
    message: Optional[str],
    registry: Dict[str, Any],
    lang: str,
) -> str:
    if message:
        return f"{message.rstrip('.')}."
    if code:
        return f"{ld._error_text(code, registry, lang).rstrip('.')}."
    return "ohne nähere Angabe."
