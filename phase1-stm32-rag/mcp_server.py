"""Read-only MCP Server for querying the local STM32 ChromaDB knowledge base.

Exposes:
- search_stm32_manual(query, chip_model="", top_k=5)
- list_indexed_manuals()
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_DIR = Path(os.environ.get("STM32_DB_DIR", BASE_DIR / "knowledge_db"))
DEFAULT_COLLECTION = os.environ.get("STM32_COLLECTION", "stm32_manuals")
DEFAULT_EMBED_MODEL = os.environ.get("STM32_EMBED_MODEL", "BAAI/bge-small-zh-v1.5")

_COLLECTION_CACHE: Dict[Tuple[str, str, str], Any] = {}


def _prepare_chroma_path(db_dir: Path) -> Path:
    """Ensure a pure-ASCII path on Windows so ChromaDB HNSW can load index binaries."""
    resolved = db_dir.resolve()
    if os.name != "nt" or str(resolved).isascii():
        return resolved

    cache_dir = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "stm32_rag_db_cache"
    src_sqlite = resolved / "chroma.sqlite3"
    dst_sqlite = cache_dir / "chroma.sqlite3"

    needs_sync = not dst_sqlite.exists()
    if not needs_sync and src_sqlite.exists():
        s_stat = src_sqlite.stat()
        d_stat = dst_sqlite.stat()
        needs_sync = (s_stat.st_size != d_stat.st_size) or (int(s_stat.st_mtime) != int(d_stat.st_mtime))

    if needs_sync:
        if cache_dir.exists():
            shutil.rmtree(cache_dir)
        shutil.copytree(resolved, cache_dir)
    return cache_dir


def get_chroma_collection(
    db_dir: Path = DEFAULT_DB_DIR,
    collection_name: str = DEFAULT_COLLECTION,
    embed_model: str = DEFAULT_EMBED_MODEL,
) -> Any:
    """Open and cache the persisted ChromaDB collection in read-only fashion."""
    cache_key = (str(db_dir.resolve()), collection_name, embed_model)
    if cache_key in _COLLECTION_CACHE:
        return _COLLECTION_CACHE[cache_key]

    try:
        import chromadb
        from chromadb.utils import embedding_functions
    except ImportError as exc:
        raise RuntimeError(
            "chromadb and sentence-transformers are required. Install via: pip install -r requirements.txt"
        ) from exc

    if not db_dir.exists():
        raise FileNotFoundError(f"ChromaDB directory not found: {db_dir}")

    # Prefer local HF cache / mirror to avoid hanging on slow networks
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

    safe_dir = _prepare_chroma_path(db_dir)
    client = chromadb.PersistentClient(path=str(safe_dir))
    try:
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=embed_model,
            local_files_only=True,
        )
    except Exception:
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=embed_model)

    col = client.get_collection(name=collection_name, embedding_function=ef)
    _COLLECTION_CACHE[cache_key] = col
    return col


def _chip_model_matches(indexed_model: str, requested_model: str) -> bool:
    """Match exact chip model or wildcard family (e.g. STM32F10XXX matches STM32F103)."""
    idx = indexed_model.strip().upper()
    req = requested_model.strip().upper()
    if not idx or not req:
        return False
    if idx == req:
        return True
    if "X" in idx:
        pattern = "^" + re.sub(r"X+", ".*", re.escape(idx)) + "$"
        if re.match(pattern, req):
            return True
    if "X" in req:
        pattern = "^" + re.sub(r"X+", ".*", re.escape(req)) + "$"
        if re.match(pattern, idx):
            return True
    # Family prefix fallback (e.g. STM32F103 vs STM32F103C8)
    return idx.startswith(req) or req.startswith(idx)


def _resolve_matching_chip_models(collection: Any, requested_model: str) -> List[str]:
    """Find all indexed chip_model values matching the requested chip/family."""
    try:
        data = collection.get(include=["metadatas"])
    except Exception:
        return [requested_model.strip().upper()]

    unique_models = {
        str(m.get("chip_model", "")).strip().upper()
        for m in (data.get("metadatas") or [])
        if m and m.get("chip_model")
    }
    matched = sorted(m for m in unique_models if _chip_model_matches(m, requested_model))
    return matched if matched else [requested_model.strip().upper()]


def format_search_results(results: Dict[str, Any]) -> str:
    """Format ChromaDB query output with mandatory file_name & page_number citations."""
    docs = (results.get("documents") or [[]])[0]
    metas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    if not docs:
        return "No matching STM32 manual excerpts found."

    lines: List[str] = []
    for idx, (doc, meta) in enumerate(zip(docs, metas), start=1):
        meta = meta or {}
        file_name = meta.get("file_name", "unknown.pdf")
        page = meta.get("page_number", "?")
        chapter = re.sub(r"\s+", " ", str(meta.get("chapter", "Unknown"))).strip()
        chip = meta.get("chip_model", "STM32")
        score_info = f" | distance={distances[idx - 1]:.4f}" if idx - 1 < len(distances) else ""
        lines.append(
            f"[{idx}] {file_name} (Page {page} | {chip} | {chapter}{score_info})\n"
            f"---\n{doc.strip()}\n"
        )
    return "\n".join(lines)


def query_collection(
    collection: Any,
    query: str,
    chip_model: str = "",
    top_k: int = 5,
) -> str:
    """Execute a semantic query against a ChromaDB-compatible collection."""
    if not query.strip():
        return "Query must not be empty."

    clamped_k = max(1, min(int(top_k), 15))
    kwargs: Dict[str, Any] = {
        "query_texts": [query.strip()],
        "n_results": clamped_k,
    }
    if chip_model.strip():
        matched = _resolve_matching_chip_models(collection, chip_model)
        if len(matched) == 1:
            kwargs["where"] = {"chip_model": matched[0]}
        else:
            kwargs["where"] = {"chip_model": {"$in": matched}}

    results = collection.query(**kwargs)
    return format_search_results(results)


def summarize_manuals_from_collection(collection: Any) -> str:
    """Summarize indexed PDF manuals and chunk counts from collection metadata."""
    data = collection.get(include=["metadatas"])
    metadatas = data.get("metadatas") or []
    if not metadatas:
        return "Knowledge base is empty. Run scripts/ingest_pdf.py first."

    counts: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"chunks": 0, "chip_model": "Unknown", "max_page": 0})
    for meta in metadatas:
        if not meta:
            continue
        fname = str(meta.get("file_name", "unknown.pdf"))
        counts[fname]["chunks"] += 1
        counts[fname]["chip_model"] = meta.get("chip_model", counts[fname]["chip_model"])
        page = int(meta.get("page_number", 0) or 0)
        if page > counts[fname]["max_page"]:
            counts[fname]["max_page"] = page

    lines = ["Indexed STM32 Manuals:"]
    for fname, info in sorted(counts.items()):
        lines.append(
            f"- {fname} | chip={info['chip_model']} | chunks={info['chunks']} | max_page={info['max_page']}"
        )
    return "\n".join(lines)


def create_mcp_server():
    """Build and configure the FastMCP server instance."""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError("Official 'mcp' Python SDK is required. Install via: pip install mcp") from exc

    mcp = FastMCP("stm32-manual-rag")

    @mcp.tool()
    def search_stm32_manual(query: str, chip_model: str = "", top_k: int = 5) -> str:
        """Search official STM32 Reference Manuals/Datasheets with exact file & page citations."""
        collection = get_chroma_collection()
        return query_collection(collection, query=query, chip_model=chip_model, top_k=top_k)

    @mcp.tool()
    def list_indexed_manuals() -> str:
        """List all STM32 PDF manuals currently indexed in the local ChromaDB."""
        collection = get_chroma_collection()
        return summarize_manuals_from_collection(collection)

    return mcp


if __name__ == "__main__":
    server = create_mcp_server()
    server.run()
