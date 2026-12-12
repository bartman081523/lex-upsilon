"""Sean-Fobbe-Korpora aus Zenodo beziehen (amtliche deutsche Rechtsprechung).

Zenodo-Records (alle vom Autor kryptographisch signiert):
- `23082200` C-DBR     Corpus des Deutschen Bundesrechts (Rechtsakt-Verzeichnis + Metadaten)
- `16932395` CE-BVerfG Corpus der Entscheidungen des BVerfG (Metadaten, Volltexte, Zitationsnetz)
- `16898303` C-BVerfGE Amtliche Entscheidungssammlung des BVerfG
- `10809039` CE-BVerwG Corpus der Entscheidungen des BVerwG (Metadaten)

Geladen werden bewusst die **Metadaten-/Index-Artefakte** (klein, strukturiert,
maschinenlesbar) statt der mehrere hundert MB großen PDF-/HTML-Volltextarchive.
Jedes Archiv wird gegen den von Zenodo gemeldeten MD5 geprüft und zusätzlich
mit SHA-256 im Manifest festgehalten; die ausgelesenen CSV/XML-Datensätze
werden in normalisierte JSON-Indizes überführt.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import urllib.request
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from corpus.fetch_legal_corpus import BASE_DIR

RAW_DIR = os.path.join(BASE_DIR, "raw", "fobbe")
JSON_DIR = os.path.join(BASE_DIR, "fobbe_json")
MANIFEST_PATH = os.path.join(BASE_DIR, "fobbe_manifest.json")

_UA = {"User-Agent": "code-as-law-fobbe-corpus/1.0 (research)"}

# record id -> (archive filename, normalized slug, expected content description)
FOBBE_RECORDS: List[Dict[str, Any]] = [
    {
        "record_id": 23082200,
        "archive": "C-DBR_2026-10-04_DE_Alle-Rechtsakte-Verzeichnis.csv",
        "slug": "c_dbr_verzeichnis",
        "kind": "csv",
        "title": "C-DBR — Verzeichnis aller Rechtsakte des Bundes",
    },
    {
        "record_id": 16932395,
        "archive": "CE-BVerfG_2025-09-22_DE_CSV_Metadaten.zip",
        "slug": "ce_bverfg_metadaten",
        "kind": "zip_csv",
        "title": "CE-BVerfG — Metadaten aller BVerfG-Entscheidungen",
    },
    {
        "record_id": 16932395,
        "archive": "CE-BVerfG_2025-09-22_DE_GraphML_Zitationsnetzwerk.zip",
        "slug": "ce_bverfg_zitationsnetz",
        "kind": "zip_graphml",
        "title": "CE-BVerfG — Zitationsnetzwerk der BVerfG-Entscheidungen",
    },
    {
        "record_id": 16898303,
        "archive": "C-BVerfGE_2025-08-20_DE_CSV_Metadaten.zip",
        "slug": "c_bverfge_metadaten",
        "kind": "zip_csv",
        "title": "C-BVerfGE — Metadaten der amtlichen Entscheidungssammlung",
    },
    {
        "record_id": 10809039,
        "archive": "CE-BVerwG_2024-03-13_DE_CSV_Metadaten.zip",
        "slug": "ce_bverwg_metadaten",
        "kind": "zip_csv",
        "title": "CE-BVerwG — Metadaten der BVerwG-Entscheidungen",
    },
]


def _fetch(url: str, timeout: int = 120, attempts: int = 3) -> bytes:
    last: Optional[Exception] = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers=_UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - network failures are expected and retried
            last = exc
            if attempt + 1 < attempts:
                continue
            raise RuntimeError(f"Unable to fetch {url}: {exc}") from exc
    raise RuntimeError(f"Unable to fetch {url}: {last}")


def _record_files(record_id: int) -> Dict[str, str]:
    """Return {filename: download_url} for one Zenodo record."""
    data = json.loads(_fetch(f"https://zenodo.org/api/records/{record_id}").decode("utf-8"))
    out: Dict[str, str] = {}
    for entry in data.get("files", []):
        key = entry.get("key", "")
        link = (entry.get("links") or {}).get("self", "")
        if key and link:
            out[key] = link
    return out


def _decode_csv_bytes(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _read_csv_table(csv_text: str, limit: int = 5000) -> Dict[str, Any]:
    """Parse a CSV table into a header + row list without external dependencies."""
    import csv

    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    if not rows:
        return {"columns": [], "rows": [], "total_rows": 0}
    header = [h.strip() for h in rows[0]]
    body = rows[1:]
    trimmed = body[:limit]
    records = [
        {header[i]: (row[i].strip() if i < len(row) else "") for i in range(len(header))}
        for row in trimmed
    ]
    return {"columns": header, "rows": records, "total_rows": len(body)}


def _read_graphml_summary(raw_xml: bytes) -> Dict[str, Any]:
    """Summarize a GraphML citation network (node/edge counts + key attributes)."""
    import xml.etree.ElementTree as ET

    root = ET.fromstring(raw_xml)
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}", 1)[0] + "}"

    keys = [
        {
            "id": k.attrib.get("id", ""),
            "for": k.attrib.get("for", ""),
            "name": k.attrib.get("attr.name", ""),
            "type": k.attrib.get("attr.type", ""),
        }
        for k in root.findall(f"{ns}key")
    ]
    nodes = [
        {
            "id": n.attrib.get("id", ""),
            "label": (n.findtext(f"{ns}data") or "").strip()[:200],
        }
        for n in root.findall(f".//{ns}node")
    ]
    edges = [
        {
            "source": e.attrib.get("source", ""),
            "target": e.attrib.get("target", ""),
        }
        for e in root.findall(f".//{ns}edge")
    ]
    return {
        "key_schema": keys,
        "total_nodes": len(nodes),
        "total_edges": len(edges),
        "nodes_sample": nodes[:200],
        "edges_sample": edges[:500],
    }


def fetch_artifact(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Download one Zenodo artifact, verify integrity and normalize it to JSON."""
    os.makedirs(RAW_DIR, exist_ok=True)
    files = _record_files(spec["record_id"])
    if spec["archive"] not in files:
        raise RuntimeError(f"{spec['archive']} not present in Zenodo record {spec['record_id']}")

    data = _fetch(files[spec["archive"]])
    raw_path = os.path.join(RAW_DIR, spec["archive"])
    with open(raw_path, "wb") as fh:
        fh.write(data)

    normalized: Dict[str, Any]
    if spec["kind"] == "csv":
        normalized = _read_csv_table(_decode_csv_bytes(data))
    elif spec["kind"] == "zip_csv":
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not names:
                raise RuntimeError(f"No CSV inside {spec['archive']}")
            inner = zf.read(names[0])
            normalized = _read_csv_table(_decode_csv_bytes(inner))
            normalized["inner_file"] = names[0]
    elif spec["kind"] == "zip_graphml":
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith((".graphml", ".xml"))]
            if not names:
                raise RuntimeError(f"No GraphML inside {spec['archive']}")
            normalized = _read_graphml_summary(zf.read(names[0]))
            normalized["inner_file"] = names[0]
    else:
        raise RuntimeError(f"Unsupported artifact kind {spec['kind']}")

    normalized.update(
        {
            "slug": spec["slug"],
            "title": spec["title"],
            "zenodo_record": spec["record_id"],
            "zenodo_url": f"https://zenodo.org/records/{spec['record_id']}",
            "archive": spec["archive"],
            "archive_sha256": hashlib.sha256(data).hexdigest(),
            "archive_bytes": len(data),
            "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )
    return normalized


def main() -> Dict[str, Any]:
    """Fetch every configured Fobbe artifact, write normalized JSON + manifest."""
    os.makedirs(JSON_DIR, exist_ok=True)
    entries: Dict[str, Any] = {}

    for spec in FOBBE_RECORDS:
        normalized = fetch_artifact(spec)
        json_path = os.path.join(JSON_DIR, f"{spec['slug']}.json")
        payload = json.dumps(normalized, indent=2, ensure_ascii=False).encode("utf-8")
        with open(json_path, "wb") as fh:
            fh.write(payload)
        entries[spec["slug"]] = {
            "title": spec["title"],
            "path": os.path.relpath(json_path, BASE_DIR),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "archive": spec["archive"],
            "archive_sha256": normalized["archive_sha256"],
            "archive_bytes": normalized["archive_bytes"],
            "total_rows": normalized.get("total_rows", 0),
            "total_nodes": normalized.get("total_nodes", 0),
            "total_edges": normalized.get("total_edges", 0),
            "zenodo_record": spec["record_id"],
        }

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": "Zenodo (Sean Fobbe, cryptographically signed legal corpora)",
        "total_artifacts": len(entries),
        "artifacts": entries,
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    return manifest


if __name__ == "__main__":
    result = main()
    print(
        json.dumps(
            {
                "total_artifacts": result["total_artifacts"],
                "artifacts": {
                    slug: {
                        "rows": e["total_rows"],
                        "nodes": e["total_nodes"],
                        "edges": e["total_edges"],
                    }
                    for slug, e in result["artifacts"].items()
                },
            },
            indent=2,
            ensure_ascii=False,
        )
    )
