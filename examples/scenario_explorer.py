"""
LexUpsilon (p2-stable/1.2) End-to-End Scenario Explorer & HTML5 Telemetry Generator.

Integrates:
1. Verified Corpus Integrity (12 statutory instruments + 24 judicial rulings + citation edges)
2. Caselaw Ratio Decidendi / Obiter Dicta & Lex Temporis resolution (`corpus/caselaw_analyzer.py`)
3. Goal-Directed s(CASP) Abduction, Multi-Answer-Set Deadlocks & #pred NLG Proof Trees
4. Canonical Verhaeltnismaessigkeit Stdlib (`Money`, `Date`, `Duration`, `default_scope`, 48h deadline)
5. Multi-DSL Gewaltenteilung & Jugendamt Autopoiesis Audit
6. AOT Transpiler metrics & runtime parity (`Python`, `TypeScript`, `Lean 4`)
"""

from __future__ import annotations

import html
import importlib.util
import json
import os
import pathlib
from typing import Any, Dict, List

import lex_transpiler as lt
import lex_upsilon as lu
from corpus.caselaw_analyzer import (
    build_caselaw_analysis,
    probe_incremental_sync_cursors,
    resolve_lex_temporis,
)
from corpus.loader import (
    build_full_legal_context,
    verify_appellate_statutory_integrity,
    verify_caselaw_integrity,
    verify_corpus_integrity,
    verify_statutory_integrity,
)

_APPELLATE_INSTRUMENT_IDS = frozenset({"EMRK", "SGB_I", "ZPO", "BVERFGG", "CRPD_DE"})
# Instruments added by the EU / expanded-UN / German social-privacy fetchers. Kept in
# their own population so the KPI "Normtexte" still describes the core corpus.
_EXTENDED_INSTRUMENT_IDS = frozenset({
    "EU_GRCH", "EU_EUV", "AEUV", "DSGVO", "JI_RL_2016_680", "EPRIVACY", "DSA", "EU_AI_ACT",
    "CAT", "CEDAW", "ICERD", "ICCPR_OP1", "ICCPR_OP2", "OP_ICESCR", "REFUGEE_CONV",
    "GENOCIDE_CONV", "ROME_STATUTE",
    "BDSG", "TDDDG", "IFG", "VWVFG", "VWGO", "SGG",
    "SGB_II", "SGB_III", "SGB_IV", "SGB_V", "SGB_VI", "SGB_VII", "SGB_X", "SGB_XI", "SGB_XII",
    "ASYLBLG",
})
# Instruments added by fetch_supplemental_statutes.py (cited but previously absent).
# Own population for the same reason as above: the KPI must stay comparable.
_SUPPLEMENTAL_INSTRUMENT_IDS = frozenset({"STPO", "RVG", "GKG"})
from dsl_adapters.blawx_parser import parse_blawx
from dsl_adapters.scasp_solver import enumerate_stable_answer_sets, solve_scasp_query
from examples.gewaltenteilung_jugendamt_audit import run_benchmark_cases

ROOT_DIR = pathlib.Path(__file__).resolve().parent.parent
STDLIB_PATH = ROOT_DIR / "corpus" / "lex" / "stdlib_verhaeltnismaessigkeit.p2law"
HTML_OUTPUT_PATH = pathlib.Path(__file__).resolve().parent / "scenario_explorer_report.html"
JSON_OUTPUT_PATH = pathlib.Path(__file__).resolve().parent / "scenario_explorer_trace.json"

SCASP_FAMILY_SCENARIO = """
#pred sgb8_emergency_custody(F) :: "Vorläufige Inobhutnahme (§ 42 Abs. 1 S. 2 SGB VIII) für @(F) begründet".
#pred imminent_child_danger(F) :: "Dringende Kindeswohlgefahr in Fall @(F) dokumentiert (Evidenzgrad A/B)".
#pred court_order_unavailable(F) :: "Familiengerichtliche Entscheidung vorab in @(F) nicht einholbar".
#pred parental_objection(F) :: "Widerspruch der Sorgeberechtigten in Fall @(F) aktenkundig".
#pred immediate_court_submission(F) :: "Unverzügliche Vorlage beim Familiengericht (<= 48h) in @(F)".
#pred less_intrusive_aid_exhausted(F) :: "Mildere ambulante Hilfen (§ 1666a BGB) in @(F) geprüft und ausgeschöpft".

sgb8_emergency_custody(F) :-
    imminent_child_danger(F),
    court_order_unavailable(F),
    less_intrusive_aid_exhausted(F),
    not unlawful_delay(F).

unlawful_delay(F) :-
    parental_objection(F),
    not immediate_court_submission(F).

% Non-stratified competence deadlock model (2 answer sets: municipal vs judicial priority)
municipal_lead(F) :- conflict(F), not judicial_stay(F).
judicial_stay(F) :- conflict(F), not municipal_lead(F).
conflict(fall_42).
"""


def run_explorer(check_remote_sync: bool = False) -> Dict[str, Any]:
    """Run all integrated pipelines and return structured telemetry."""
    full_ctx = build_full_legal_context()
    statutory = full_ctx["instruments"]
    # Three populations are reported separately so a new download is visible rather
    # than silently inflating one number: core+statutory, appellate, and the extended
    # EU/UN/social-privacy corpus.
    statutory_appellate = {k: v for k, v in statutory.items() if k in _APPELLATE_INSTRUMENT_IDS}
    statutory_extended = {
        k: v for k, v in statutory.items()
        if k in _EXTENDED_INSTRUMENT_IDS and k not in _APPELLATE_INSTRUMENT_IDS
    }
    statutory_supplemental = {
        k: v for k, v in statutory.items()
        if k in _SUPPLEMENTAL_INSTRUMENT_IDS
    }
    statutory_legacy = {
        k: v for k, v in statutory.items()
        if k not in _APPELLATE_INSTRUMENT_IDS
        and k not in _EXTENDED_INSTRUMENT_IDS
        and k not in _SUPPLEMENTAL_INSTRUMENT_IDS
    }
    caselaw_meta = verify_caselaw_integrity()
    caselaw_analysis = build_caselaw_analysis()

    remote_sync: Dict[str, Any]
    if check_remote_sync:
        try:
            remote_sync = {"status": "online", **probe_incremental_sync_cursors()}
        except Exception as exc:  # pragma: no cover - network dependent
            remote_sync = {"status": "offline", "error": str(exc)}
    else:
        remote_sync = {"status": "skipped_local_mode"}

    # Canonical Proportionality Stdlib execution + Python/TS/Lean4 transpilation check
    stdlib_src = STDLIB_PATH.read_text(encoding="utf-8")
    ast = lu.parse(stdlib_src)
    static_notes = lu.verify_static_stability(ast)
    bijection_ok = lu.parse(lu.emit(ast, unicode_mode=False)) == ast

    stdlib_ctx = {
        "lex": {"dignity_inviolable": True, "reciprocity_axiom": True, "equilibrium_anchor": 0.5},
        "evidence": {
            "state_or_system_is_party": True,
            "custody_start_iso": "2026-05-01T10:00:00",
            "court_submission_iso": "2026-05-02T14:00:00",
            "mild_support_available": True,
            "imminent_grave_danger": False,
            "mild_support_sufficient": True,
            "claim_grade": "A",
            "superposition_mode": "Type_A",
            "amp_accommodate_re": 0.85,
            "amp_accommodate_im": 0.15,
            "non_discrimination_invariant": True,
        },
        "audit": {
            "flags": [{"label": "steelman_ok", "severity": 1, "mitigated": True}],
            "steelman_present": True,
            "self_falsifiable": True,
            "burden_met": True,
            "epsilon_probes": {k: 0.05 for k in lu.EPSILON_KEYS},
        },
        "trace": {},
    }
    eval_res = lu.evaluate(ast, stdlib_ctx)

    py_src = lt.transpile_to_python(ast)
    ts_src = lt.transpile_to_typescript(ast)
    lean_src = lt.transpile_to_lean4(ast)

    # Verify in-memory Python AOT execution parity
    py_ns: Dict[str, Any] = {}
    exec(compile(py_src, "<transpiled_stdlib>", "exec"), py_ns)
    compiled_res = py_ns["evaluate_compiled"](stdlib_ctx)
    python_parity = compiled_res["results"] == eval_res["results"]

    # s(CASP) abductive & non-stratified multi-model proof
    doc = parse_blawx(SCASP_FAMILY_SCENARIO, title="SGB8_42_Explorer")
    abductive_query = solve_scasp_query(
        doc,
        "sgb8_emergency_custody(fall_42)",
        ground_facts=[("imminent_child_danger", ("fall_42",))],
        allow_open_abduction=True,
    )
    deadlock_models = enumerate_stable_answer_sets(doc)

    # Jugendamt separation-of-powers benchmark
    jugendamt_regimes = run_benchmark_cases()

    # Precedent distinguishing + epoch freeze governance probe
    temporis_sample = {
        "GG_1949": resolve_lex_temporis("GG", "1949-06-01"),
        "GG_2025": resolve_lex_temporis("GG", "2025-11-15"),
        "SGB8_2021_KJSG": resolve_lex_temporis("SGB_VIII", "2021-07-01"),
    }

    trace: Dict[str, Any] = {
        "corpus": {
            "statutory_count": len(statutory_legacy),
            "statutory_instruments": statutory,
            "statutory_appellate_count": len(statutory_appellate),
            "statutory_appellate_instruments": sorted(statutory_appellate),
            "statutory_extended_count": len(statutory_extended),
            "statutory_extended_instruments": sorted(statutory_extended),
            "statutory_supplemental_count": len(statutory_supplemental),
            "statutory_supplemental_instruments": sorted(statutory_supplemental),
            "caselaw_buckets": caselaw_meta,
            "caselaw_analyzed": caselaw_analysis["total_decisions_analyzed"],
            "caselaw_with_ratio": caselaw_analysis["decisions_with_ratio_extracted"],
            "caselaw_citation_edges": caselaw_analysis["total_citation_edges"],
            "sample_decisions": caselaw_analysis["decisions"][:8],
            "lex_temporis_probes": temporis_sample,
            "remote_sync": remote_sync,
        },
        "stdlib_verhaeltnismaessigkeit": {
            "laws_anchored": [lw.ref for lw in ast.laws],
            "static_notes": static_notes,
            "bijection_ok": bijection_ok,
            "results": eval_res["results"],
            "chosen_measure": eval_res["state"]["trace"]["chosen_measure"],
            "verdict": eval_res["state"]["trace"]["verdict"],
            "aid_within_budget": eval_res["state"]["trace"]["aid_within_budget"],
            "custody_48h_timely": eval_res["state"]["trace"]["custody_48h_timely"],
        },
        "transpiler": {
            "python_lines": len(py_src.splitlines()),
            "typescript_lines": len(ts_src.splitlines()),
            "lean4_lines": len(lean_src.splitlines()),
            "python_runtime_parity": python_parity,
        },
        "scasp_reasoning": {
            "abductive_satisfiable": abductive_query["satisfiable"],
            "abduced_facts": (
                abductive_query["models"][0]["abduced_facts"] if abductive_query["models"] else []
            ),
            "explanation_lines": (
                abductive_query["models"][0]["explanation_lines"] if abductive_query["models"] else []
            ),
            "deadlock_answer_sets": [sorted(m) for m in deadlock_models],
        },
        "jugendamt_autopoiesis": jugendamt_regimes,
    }
    return trace


def render_html_report(trace: Dict[str, Any]) -> str:
    """Render a self-contained dark-mode HTML5 diagnostic report from a live trace."""
    corp = trace["corpus"]
    std = trace["stdlib_verhaeltnismaessigkeit"]
    tr = trace["transpiler"]
    sc = trace["scasp_reasoning"]
    ja = trace["jugendamt_autopoiesis"]

    stat_rows = "\n".join(
        f"<tr><td><code>{html.escape(k)}</code></td><td>{html.escape(str(v.get('title_de', v.get('title', k))))}</td>"
        f"<td class='mono'>{v.get('total_articles', v.get('nodes_or_sections', 0))}</td>"
        f"<td class='mono dim'>{html.escape(str(v.get('sha256', ''))[:16])}…</td></tr>"
        for k, v in sorted(corp["statutory_instruments"].items())
    )

    decision_cards = "\n".join(
        f"""<article class="card decision-card" data-court="{html.escape(d.get('court', ''))}">
          <div class="card-head">
            <span class="badge tier-{d.get('court_tier', 1)}">Tier {d.get('court_tier', 1)}</span>
            <span class="mono">{html.escape(d.get('file_number') or d.get('case_id', ''))}</span>
            <span class="dim">{html.escape(d.get('decision_date', ''))}</span>
          </div>
          <h4>{html.escape(d.get('court', 'Gericht'))}</h4>
          <p class="dim"><strong>Zitierte Normen:</strong> {html.escape(', '.join(d.get('cited_norms', [])[:6]) or '—')}</p>
          <p><strong>Ratio Decidendi ({len(d.get('ratio_decidendi', []))}):</strong> {html.escape((d.get('ratio_decidendi') or ['(kein Leitsatz-Absatz extrahiert)'])[0][:220])}…</p>
        </article>"""
        for d in corp["sample_decisions"]
    )

    proof_lines = "\n".join(
        f"<li><code>{html.escape(line)}</code></li>"
        for line in sc.get("explanation_lines", [])
    )

    deadlock_badges = " ".join(
        f"<span class='badge neutral'>Model #{idx + 1}: {', '.join(html.escape(a) for a in m)}</span>"
        for idx, m in enumerate(sc.get("deadlock_answer_sets", []))
    )

    ja_cards = ""
    for key, item in ja.items():
        auto = item.get("autopoiesis", {})
        status = item.get("lex_status", "")
        badge_cls = "ok" if status == "VERIFIED" else "danger"
        ja_cards += f"""
        <article class="card">
          <div class="card-head">
            <span class="badge {badge_cls}">{html.escape(status)}</span>
            <span class="mono">{html.escape(item.get('case', key))}</span>
          </div>
          <p><strong>Autopoiesis Index:</strong> <code>{auto.get('autopoiesis_index', '—')}</code>
          ({html.escape(str(auto.get('regime', '')))})</p>
          <p><strong>Catala Role Conflict:</strong> <code>{item.get('catala_dual_role_conflict')}</code> ·
          <strong>Rego Denies:</strong> <code>{len(item.get('rego_denies', []))}</code></p>
          <p class="dim">{html.escape(item.get('lex_error') or str(item.get('lex_trace_summary', {}))[:180])}</p>
        </article>"""

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="description" content="LexUpsilon p2-stable/1.2 AI Governance & Judicial Reasoning Scenario Explorer Report" />
  <title>LexUpsilon · Code-as-Law Scenario Explorer</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg: #0b0f17;
      --surface: #131a26;
      --surface-2: #1a2333;
      --border: #263248;
      --text: #e6edf7;
      --dim: #92a2bd;
      --accent: #6366f1;
      --accent-soft: rgba(99, 102, 241, 0.16);
      --ok: #10b981;
      --warn: #f59e0b;
      --danger: #ef4444;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: 'Inter', system-ui, -apple-system, sans-serif;
      background: radial-gradient(circle at top right, #162038, var(--bg) 55%);
      color: var(--text);
      line-height: 1.55;
      padding: 2rem 1.5rem 4rem;
    }}
    main {{ max-width: 1180px; margin: 0 auto; }}
    header {{
      border: 1px solid var(--border);
      background: linear-gradient(135deg, rgba(99,102,241,0.14), rgba(16,185,129,0.06));
      border-radius: 16px;
      padding: 2rem;
      margin-bottom: 1.75rem;
      backdrop-filter: blur(10px);
    }}
    h1 {{ margin: 0 0 0.5rem; font-size: 1.85rem; letter-spacing: -0.02em; }}
    h2 {{ margin: 2rem 0 1rem; font-size: 1.25rem; border-bottom: 1px solid var(--border); padding-bottom: 0.4rem; }}
    .mono, code {{ font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 0.88em; }}
    .dim {{ color: var(--dim); }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 1rem;
      margin-bottom: 1.75rem;
    }}
    .kpi {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.15rem;
      transition: transform 0.18s ease, border-color 0.18s ease;
    }}
    .kpi:hover {{ transform: translateY(-2px); border-color: var(--accent); }}
    .kpi .val {{ font-size: 1.6rem; font-weight: 700; color: var(--text); }}
    .kpi .lbl {{ font-size: 0.82rem; color: var(--dim); text-transform: uppercase; letter-spacing: 0.05em; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 1rem; }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.2rem;
    }}
    .card-head {{ display: flex; gap: 0.6rem; align-items: center; flex-wrap: wrap; margin-bottom: 0.5rem; }}
    .badge {{
      display: inline-block;
      padding: 0.18rem 0.55rem;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 600;
      background: var(--accent-soft);
      color: #a5b4fc;
      border: 1px solid rgba(99, 102, 241, 0.35);
    }}
    .badge.ok {{ background: rgba(16,185,129,0.16); color: #6ee7b7; border-color: rgba(16,185,129,0.35); }}
    .badge.danger {{ background: rgba(239,68,68,0.16); color: #fca5a5; border-color: rgba(239,68,68,0.35); }}
    table {{ width: 100%; border-collapse: collapse; background: var(--surface); border-radius: 12px; overflow: hidden; border: 1px solid var(--border); }}
    th, td {{ text-align: left; padding: 0.65rem 0.85rem; border-bottom: 1px solid var(--border); font-size: 0.9rem; }}
    th {{ background: var(--surface-2); color: var(--dim); font-weight: 600; }}
    .filter-bar {{ display: flex; gap: 0.5rem; margin-bottom: 0.9rem; flex-wrap: wrap; }}
    input[type="search"] {{
      background: var(--surface-2);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 0.5rem 0.85rem;
      border-radius: 8px;
      min-width: 260px;
    }}
    ul.proof {{ list-style: none; padding-left: 0; margin: 0.6rem 0; }}
    ul.proof li {{ padding: 0.25rem 0.5rem; border-left: 2px solid var(--accent); margin-bottom: 0.25rem; background: var(--surface-2); }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>LexUpsilon <code>p2-stable/1.2</code> · AI-Governance &amp; Judicial Scenario Explorer</h1>
    <p class="dim">Verifizierter Live-Trace über deutsches &amp; UN-Normenkorpus, BVerfG/BGH-Rechtsprechung, s(CASP)-Abduktion, Verhältnismäßigkeits-Stdlib und AOT-Transpiler (Python / TypeScript / Lean 4).</p>
  </header>

  <section class="kpi-grid" aria-label="Systemkennzahlen">
    <div class="kpi"><div class="lbl">Normtexte (SHA-256)</div><div class="val">{len(corp['statutory_instruments'])}</div><div class="dim">{corp['statutory_count']} Kern + {corp['statutory_appellate_count']} Appellationsgrundlage + {corp['statutory_extended_count']} EU/UN + {corp['statutory_supplemental_count']} Ergaenzung</div></div>
    <div class="kpi"><div class="lbl">Gerichtsentscheidungen</div><div class="val">{corp['caselaw_analyzed']}</div><div class="dim">{corp['caselaw_with_ratio']} mit Ratio Decidendi · {corp['caselaw_citation_edges']} Zitatkanten</div></div>
    <div class="kpi"><div class="lbl">Stdlib Verdict</div><div class="val mono" style="font-size:1.15rem">{html.escape(str(std['verdict']))}</div><div class="dim">Maßnahme: {html.escape(str(std['chosen_measure']))} · 48h OK: {std['custody_48h_timely']}</div></div>
    <div class="kpi"><div class="lbl">AOT Transpiler</div><div class="val">Py · TS · Lean4</div><div class="dim">Python-Parität: {tr['python_runtime_parity']} ({tr['python_lines']}/{tr['typescript_lines']}/{tr['lean4_lines']} LOC)</div></div>
  </section>

  <section>
    <h2>1. Verhältnismäßigkeits-Stdlib &amp; AOT-Parität</h2>
    <div class="card">
      <p><strong>Literate Law Anchors:</strong> {html.escape(', '.join(std['laws_anchored']))}</p>
      <p><strong>Exact Money Budget (&lt;= 2500.00 EUR):</strong> <code>{std['aid_within_budget']}</code> · <strong>ASCII/Unicode Bijection:</strong> <code>{std['bijection_ok']}</code></p>
      <p class="dim">Static Stability Checks: {html.escape(' | '.join(std['static_notes']))}</p>
    </div>
  </section>

  <section>
    <h2>2. Goal-Directed s(CASP) Abduktion &amp; Multi-Answer-Set Deadlock</h2>
    <div class="grid-2">
      <div class="card">
        <h3>Abduktive Proof-Suche: <code>sgb8_emergency_custody(fall_42)</code></h3>
        <p><strong>Erfüllbar via Abduktion:</strong> <code>{sc['abductive_satisfiable']}</code></p>
        <p><strong>Fehlende Nachweise:</strong> <code>{html.escape(', '.join(sc['abduced_facts']) or 'keine')}</code></p>
        <ul class="proof">{proof_lines}</ul>
      </div>
      <div class="card">
        <h3>Nicht-stratifizierter Kompetenzkonflikt (Even NAF Cycle)</h3>
        <p class="dim">Reihenfolgeunabhängige stabile Antwortmengen bei wechselseitiger Blockade (<code>municipal_lead</code> vs <code>judicial_stay</code>):</p>
        <div>{deadlock_badges}</div>
      </div>
    </div>
  </section>

  <section>
    <h2>3. Gewaltenteilung &amp; Jugendamt-Autopoiesis</h2>
    <div class="grid-2">{ja_cards}</div>
  </section>

  <section>
    <h2>4. Rechtsprechungs-Analyse (Ratio Decidendi &amp; Instanzenzug)</h2>
    <div class="filter-bar">
      <input id="courtFilter" type="search" placeholder="Gericht oder Aktenzeichen filtern…" aria-label="Entscheidungen filtern" />
    </div>
    <div class="grid-2" id="decisionGrid">{decision_cards}</div>
  </section>

  <section>
    <h2>5. Verifizierte Normen-Instrumente</h2>
    <table>
      <thead><tr><th>Key</th><th>Titel</th><th>Knoten</th><th>SHA-256</th></tr></thead>
      <tbody>{stat_rows}</tbody>
    </table>
  </section>
</main>
<script>
  const input = document.getElementById('courtFilter');
  const cards = Array.from(document.querySelectorAll('.decision-card'));
  if (input) {{
    input.addEventListener('input', (e) => {{
      const q = (e.target.value || '').toLowerCase().trim();
      for (const c of cards) {{
        c.style.display = !q || c.textContent.toLowerCase().includes(q) ? '' : 'none';
      }}
    }});
  }}
</script>
</body>
</html>
"""


def main() -> None:
    trace = run_explorer(check_remote_sync=False)
    JSON_OUTPUT_PATH.write_text(json.dumps(trace, indent=2, ensure_ascii=False), encoding="utf-8")
    HTML_OUTPUT_PATH.write_text(render_html_report(trace), encoding="utf-8")
    print(
        json.dumps(
            {
                "statutory_count": trace["corpus"]["statutory_count"],
                "statutory_instruments_total": len(
                    trace["corpus"]["statutory_instruments"]
                ),
                "caselaw_analyzed": trace["corpus"]["caselaw_analyzed"],
                "stdlib_verdict": trace["stdlib_verhaeltnismaessigkeit"]["verdict"],
                "python_runtime_parity": trace["transpiler"]["python_runtime_parity"],
                "abduced_count": len(trace["scasp_reasoning"]["abduced_facts"]),
                "deadlock_models": len(trace["scasp_reasoning"]["deadlock_answer_sets"]),
                "html_report": str(HTML_OUTPUT_PATH),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
