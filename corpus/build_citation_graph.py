"""Zitationsgraph des BVerfG: Einlesen, Kennzahlen, PageRank.

Quelle: Sean Fobbe, `CE-BVerfG_2025-09-22_DE_GraphML_Zitationsnetzwerk.zip`
(Zenodo 16932395, CC0). Der Zip enthält ein igraph-GraphML mit 14.674 Knoten
und 99.323 gewichteten Kanten. Eine Kante A → B bedeutet: Entscheidung A
zitiert Entscheidung B; das Gewicht ist die Zahl der Zitate.

Was hier berechnet wird
-----------------------
* **PageRank** — gewichtete Autorität im Präjudiziennetz. Ein Urteil, das von
  vielen hochrangigen Urteilen zitiert wird, ist ein tragender Anker; ein
  Urteil mit vielen ausgehenden Kanten ist eher ein Übersichtsbeschluss.
* **In-/Out-Degree** — rohe Zitationszahlen, getrennt nach Zahl der
  Entscheidungen und Summe der Zitatstellen.
* **Zitationsjahrgänge** — für jede Entscheidung, in welchen Jahren sie zitiert
  wurde. Damit lässt sich eine Ruhephase („dormant doctrine") von einer
  beständigen Linie unterscheiden.

Die Kanten laufen von der zitierenden zur zitierten Entscheidung. PageRank
verteilt Gewicht daher entlang der Zitierrichtung: wer zitiert wird, gewinnt.
"""

from __future__ import annotations

import json
import os
import re
import zipfile
from typing import Any, Dict, Iterable, List, Tuple

CORPUS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CORPUS_DIR)
FOBBE_DIR = os.path.join(CORPUS_DIR, "fobbe_json")
GRAPH_ZIP = os.path.join(CORPUS_DIR, "raw", "fobbe",
                         "CE-BVerfG_2025-09-22_DE_GraphML_Zitationsnetzwerk.zip")
OUT_PATH = os.path.join(FOBBE_DIR, "ce_bverfg_citation_graph.json")

_NODE_RE = re.compile(r'<node id="([^"]+)">(.*?)</node>', re.DOTALL)
_EDGE_RE = re.compile(r'<edge source="([^"]+)" target="([^"]+)">(.*?)</edge>', re.DOTALL)
_DATA_RE = re.compile(r'<data key="([^"]+)">(.*?)</data>', re.DOTALL)
_WEIGHT_RE = re.compile(r'<data key="e_weight">([^<]*)</data>')

# Node attributes we keep. Everything else stays in the raw archive.
_KEEP = (
    "v_name", "v_graphkey", "v_entscheidungsjahr", "v_spruchkoerper_typ",
    "v_spruchkoerper_az", "v_registerzeichen", "v_verfahrensart",
    "v_aktenzeichen", "v_band", "v_praesi", "v_bverfge",
)


# igraph encodes a missing numeric attribute as the smallest int32. That is an
# absence marker, not a year; rendering it as "-2147483648" would corrupt every
# year-based analysis.
_IGRAPH_NA = -2147483648


def _clean(raw: str) -> str:
    return (raw.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
               .replace("&quot;", '"').replace("&#39;", "'").strip())


def _year(raw: str) -> str:
    """Return the decision year, or an empty string when igraph stored NA."""
    text = _clean(raw)
    if not text:
        return ""
    try:
        value = int(float(text))
    except ValueError:
        return ""
    if value == _IGRAPH_NA or value < 1000 or value > 2100:
        return ""
    return str(value)


def extract_graph(zip_path: str = GRAPH_ZIP) -> Tuple[Dict[str, Dict[str, Any]], List[Tuple[str, str, int]]]:
    """Read the GraphML archive into (nodes, weighted edges).

    Returns nodes keyed by graph id, and edges as (source, target, weight).
    The function is pure: it reads the archive, it never writes.
    """
    if not os.path.exists(zip_path):
        raise FileNotFoundError(f"Zitationsgraph nicht vorhanden: {zip_path}")

    with zipfile.ZipFile(zip_path) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".graphml"))
        text = zf.read(name).decode("utf-8", "replace")

    nodes: Dict[str, Dict[str, Any]] = {}
    for node_id, body in _NODE_RE.findall(text):
        attrs: Dict[str, Any] = {}
        for key, value in _DATA_RE.findall(body):
            if key in _KEEP:
                attrs[key[2:]] = _clean(value)
        nodes[node_id] = attrs

    edges: List[Tuple[str, str, int]] = []
    for source, target, body in _EDGE_RE.findall(text):
        m = _WEIGHT_RE.search(body)
        weight = int(m.group(1)) if m and m.group(1).strip().isdigit() else 1
        if source in nodes and target in nodes:
            edges.append((source, target, weight))

    if not nodes:
        raise RuntimeError("GraphML enthielt keine Knoten — Formatänderung?")
    return nodes, edges


def pagerank(
    node_ids: Iterable[str],
    edges: Iterable[Tuple[str, str, int]],
    damping: float = 0.85,
    iterations: int = 60,
    tolerance: float = 1e-10,
) -> Dict[str, float]:
    """Weighted PageRank along the citation direction.

    Citation graphs are extremely concentrated: a handful of anchor decisions
    absorb most links. Power iteration converges in well under a hundred steps at
    this size (14.674 nodes), so there is no need for a sparse-matrix dependency.
    """
    ids = list(node_ids)
    n = len(ids)
    if n == 0:
        return {}

    out_weight: Dict[str, float] = {i: 0.0 for i in ids}
    incoming: Dict[str, List[Tuple[str, float]]] = {i: [] for i in ids}
    for source, target, weight in edges:
        if source not in out_weight or target not in incoming:
            continue
        out_weight[source] += weight
        incoming[target].append((source, float(weight)))

    rank = {i: 1.0 / n for i in ids}
    base = (1.0 - damping) / n

    for _ in range(iterations):
        nxt = {i: base for i in ids}
        dangling = 0.0
        for i in ids:
            if out_weight[i] == 0.0:
                dangling += rank[i]
        dangling_share = damping * dangling / n
        for i in ids:
            nxt[i] += dangling_share
        for target, sources in incoming.items():
            total = 0.0
            for source, weight in sources:
                if out_weight[source] > 0:
                    total += rank[source] * weight / out_weight[source]
            nxt[target] += damping * total
        delta = sum(abs(nxt[i] - rank[i]) for i in ids)
        rank = nxt
        if delta < tolerance:
            break

    # Normalise to sum 1 so values are comparable as shares.
    total = sum(rank.values()) or 1.0
    return {i: v / total for i, v in rank.items()}


def build_graph_index(zip_path: str = GRAPH_ZIP) -> Dict[str, Any]:
    """Build the persisted graph index: nodes, degrees, PageRank, epochs."""
    nodes, edges = extract_graph(zip_path)
    rank = pagerank(nodes.keys(), edges)

    in_degree: Dict[str, int] = {i: 0 for i in nodes}
    out_degree: Dict[str, int] = {i: 0 for i in nodes}
    in_weight: Dict[str, int] = {i: 0 for i in nodes}
    out_weight: Dict[str, int] = {i: 0 for i in nodes}
    cited_years: Dict[str, Dict[str, int]] = {}

    year_of = {i: _year(a.get("entscheidungsjahr")) for i, a in nodes.items()}

    for source, target, weight in edges:
        out_degree[source] += 1
        in_degree[target] += 1
        out_weight[source] += weight
        in_weight[target] += weight
        year = year_of.get(source, "")
        if year:
            bucket = cited_years.setdefault(target, {})
            bucket[year] = bucket.get(year, 0) + 1

    record_nodes: List[Dict[str, Any]] = []
    for node_id, attrs in nodes.items():
        record_nodes.append(
            {
                "id": node_id,
                "label": attrs.get("name") or attrs.get("graphkey") or node_id,
                "year": _year(attrs.get("entscheidungsjahr")) or None,
                "chamber": attrs.get("spruchkoerper_typ") or None,
                "senate": attrs.get("spruchkoerper_az") or None,
                "registerzeichen": attrs.get("registerzeichen") or None,
                "procedure": attrs.get("verfahrensart") or None,
                "aktenzeichen": attrs.get("aktenzeichen") or None,
                "band": attrs.get("band") or None,
                "president": attrs.get("praesi") or None,
                "official_collection": (attrs.get("bverfge") or "").lower() == "true",
                "pagerank": round(rank.get(node_id, 0.0), 12),
                "cited_by": in_degree.get(node_id, 0),
                "citation_weight_received": in_weight.get(node_id, 0),
                "cites": out_degree.get(node_id, 0),
                "citation_years": sorted(cited_years.get(node_id, {}).items()),
            }
        )

    record_nodes.sort(key=lambda r: r["pagerank"], reverse=True)

    return {
        "slug": "ce_bverfg_citation_graph",
        "title": "BVerfG-Zitationsnetzwerk (Sean Fobbe, Zenodo 16932395)",
        "source_archive": os.path.basename(zip_path),
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "total_citation_weight": sum(w for _, _, w in edges),
        "damping": 0.85,
        "direction": "zitierende Entscheidung -> zitierte Entscheidung",
        "nodes": record_nodes,
        "edges": [[s, t, w] for s, t, w in edges],
    }


def load_graph_index(path: str = OUT_PATH) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def authority_by_label(graph: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Map a decision label (`BVerfGE 1, 1`) to its graph record."""
    return {n["label"]: n for n in graph["nodes"]}


def main() -> Dict[str, Any]:
    os.makedirs(FOBBE_DIR, exist_ok=True)
    graph = build_graph_index()
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(graph, fh, ensure_ascii=False)
    top = graph["nodes"][:5]
    print(json.dumps(
        {
            "nodes": graph["total_nodes"],
            "edges": graph["total_edges"],
            "citation_weight": graph["total_citation_weight"],
            "top_by_pagerank": [
                {"label": n["label"], "pagerank": n["pagerank"], "cited_by": n["cited_by"]}
                for n in top
            ],
            "written": os.path.relpath(OUT_PATH, ROOT_DIR),
        },
        ensure_ascii=False,
        indent=2,
    ))
    return graph


if __name__ == "__main__":
    main()
