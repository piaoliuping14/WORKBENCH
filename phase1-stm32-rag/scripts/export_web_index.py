"""Export persisted ChromaDB manual chunks into a compact static JSON index for GitHub Pages.

Output: ../phase3-personal-site/docs/public/data/stm32-index.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mcp_server import DEFAULT_DB_DIR, get_chroma_collection


def export_static_index(db_dir: Path, out_path: Path) -> Dict[str, Any]:
    """Read all chunks from ChromaDB and write a compact JSON search index."""
    col = get_chroma_collection(db_dir=db_dir)
    raw = col.get(include=["documents", "metadatas"])
    documents = raw.get("documents") or []
    metadatas = raw.get("metadatas") or []

    manual_map: Dict[str, int] = {}
    manuals: List[Dict[str, Any]] = []
    manual_stats: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"chunks": 0, "max_page": 0, "chip_model": "STM32"}
    )

    docs: List[Dict[str, Any]] = []
    for idx, (doc_text, meta) in enumerate(zip(documents, metadatas)):
        meta = meta or {}
        fname = str(meta.get("file_name", "unknown.pdf"))
        chip = str(meta.get("chip_model", "STM32"))
        page = int(meta.get("page_number", 0) or 0)
        chapter = re.sub(r"\s+", " ", str(meta.get("chapter", "Unknown"))).strip()
        text = re.sub(r"[ \t]+", " ", str(doc_text or "")).strip()

        if fname not in manual_map:
            manual_map[fname] = len(manuals)
            manuals.append({"file_name": fname, "chip_model": chip, "chunks": 0, "max_page": 0})

        f_idx = manual_map[fname]
        manual_stats[fname]["chunks"] += 1
        manual_stats[fname]["chip_model"] = chip
        if page > manual_stats[fname]["max_page"]:
            manual_stats[fname]["max_page"] = page

        docs.append(
            {
                "i": idx,
                "f": f_idx,
                "p": page,
                "c": chapter,
                "t": text,
            }
        )

    for m in manuals:
        st = manual_stats[m["file_name"]]
        m["chunks"] = st["chunks"]
        m["max_page"] = st["max_page"]

    # Sort deterministically by manual index then page number
    docs.sort(key=lambda d: (d["f"], d["p"], d["i"]))
    for new_i, d in enumerate(docs):
        d["i"] = new_i

    payload = {
        "version": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_chunks": len(docs),
        "manuals": manuals,
        "docs": docs,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))

    return payload


def main() -> int:
    default_out = ROOT.parent / "phase3-personal-site" / "docs" / "public" / "data" / "stm32-index.json"
    parser = argparse.ArgumentParser(description="Export STM32 ChromaDB index to static JSON.")
    parser.add_argument("--db-dir", type=Path, default=DEFAULT_DB_DIR)
    parser.add_argument("--out", type=Path, default=default_out)
    args = parser.parse_args()

    payload = export_static_index(args.db_dir, args.out)
    size_mb = args.out.stat().st_size / (1024 * 1024)
    print(f"[EXPORT] Wrote {payload['total_chunks']} chunks across {len(payload['manuals'])} manuals -> {args.out} ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
