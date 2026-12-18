"""STM32 official manual PDF ingestion script.

Parses PDFs in docs_raw/ with PyMuPDF (fitz), preserves chapter/page/chip_model
metadata, splits text into 500-800 char chunks with 100-char overlap (avoiding
mid-line breaks in register tables), and persists embeddings into ChromaDB.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

DEFAULT_CHUNK_SIZE = 700
DEFAULT_MIN_CHUNK_SIZE = 500
DEFAULT_OVERLAP = 100
DEFAULT_COLLECTION = "stm32_manuals"
DEFAULT_EMBED_MODEL = "BAAI/bge-small-zh-v1.5"

CHIP_PATTERN = re.compile(r"(STM32[A-Z0-9]{2,8})", re.IGNORECASE)
CHAPTER_PATTERN = re.compile(
    r"^(?:Chapter\s+\d+[:.\s]+.+|\d+(?:\.\d+){0,2}\s+[A-Z][A-Za-z0-9\s\-_/()]{3,80})$",
    re.MULTILINE,
)


@dataclass(frozen=True)
class ManualChunk:
    chunk_id: str
    text: str
    file_name: str
    page_number: int
    chapter: str
    chip_model: str


def infer_chip_model(file_name: str, sample_text: str = "") -> str:
    """Infer STM32 chip/family model from filename first, then sample text."""
    for source in (file_name, sample_text[:2000]):
        match = CHIP_PATTERN.search(source)
        if match:
            return match.group(1).upper()
    return "STM32_GENERIC"


def detect_chapter(page_text: str, current_chapter: str = "Unknown") -> str:
    """Detect the latest chapter/section heading on a page."""
    matches = CHAPTER_PATTERN.findall(page_text)
    if matches:
        return re.sub(r"\s+", " ", matches[-1]).strip()[:120]
    return current_chapter


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> List[str]:
    """Split text into chunks of ~500-800 chars with overlap, preferring line boundaries."""
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    text_len = len(cleaned)

    while start < text_len:
        end = min(start + chunk_size, text_len)
        if end < text_len:
            # Prefer breaking on a newline (keeps register table rows intact)
            nl_pos = cleaned.rfind("\n", start + max(100, chunk_size // 2), end)
            if nl_pos != -1:
                end = nl_pos + 1
            else:
                sp_pos = cleaned.rfind(" ", start + max(100, chunk_size // 2), end)
                if sp_pos != -1:
                    end = sp_pos + 1

        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)

        if end >= text_len:
            break
        next_start = max(start + 1, end - overlap)
        start = next_start

    return chunks


def make_chunk_id(file_name: str, page_number: int, idx: int, text: str) -> str:
    digest = hashlib.sha1(f"{file_name}:{page_number}:{idx}:{text[:64]}".encode("utf-8")).hexdigest()[:16]
    return f"{file_name}_p{page_number}_{idx}_{digest}"


def extract_pdf_chunks(
    pdf_path: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> List[ManualChunk]:
    """Extract and chunk a single PDF file using PyMuPDF (fitz)."""
    try:
        import pymupdf as fitz  # PyMuPDF >= 1.24
    except ImportError:
        try:
            import fitz  # fallback for older PyMuPDF
        except ImportError as exc:
            raise RuntimeError(
                "PyMuPDF (pymupdf) is required for PDF parsing. Install via: pip install pymupdf"
            ) from exc

    doc = fitz.open(str(pdf_path))
    file_name = pdf_path.name
    first_page_text = doc[0].get_text("text") if len(doc) > 0 else ""
    chip_model = infer_chip_model(file_name, first_page_text)
    current_chapter = "Front Matter"
    all_chunks: List[ManualChunk] = []

    try:
        for page_idx in range(len(doc)):
            page_num = page_idx + 1
            page_text = doc[page_idx].get_text("text") or ""
            if not page_text.strip():
                continue

            current_chapter = detect_chapter(page_text, current_chapter)
            for idx, piece in enumerate(chunk_text(page_text, chunk_size=chunk_size, overlap=overlap)):
                all_chunks.append(
                    ManualChunk(
                        chunk_id=make_chunk_id(file_name, page_num, idx, piece),
                        text=piece,
                        file_name=file_name,
                        page_number=page_num,
                        chapter=current_chapter,
                        chip_model=chip_model,
                    )
                )
    finally:
        doc.close()

    return all_chunks


def ingest_chunks_to_chroma(
    chunks: Iterable[ManualChunk],
    db_dir: Path,
    collection_name: str = DEFAULT_COLLECTION,
    embed_model: str = DEFAULT_EMBED_MODEL,
    batch_size: int = 128,
) -> int:
    """Persist ManualChunk items into a local ChromaDB directory.

    On Windows, ChromaDB's HNSW C++ backend fails to write/load index binaries when
    the target path contains non-ASCII characters. When detected, we build in a
    pure-ASCII staging directory and mirror the complete database back to db_dir.
    """
    try:
        import chromadb
        from chromadb.utils import embedding_functions
    except ImportError as exc:
        raise RuntimeError(
            "chromadb and sentence-transformers are required. Install via: pip install -r requirements.txt"
        ) from exc

    db_dir = db_dir.resolve()
    db_dir.mkdir(parents=True, exist_ok=True)
    use_ascii_staging = os.name == "nt" and not str(db_dir).isascii()
    work_dir = (
        Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "stm32_rag_db_staging"
        if use_ascii_staging
        else db_dir
    )
    if use_ascii_staging:
        if work_dir.exists():
            shutil.rmtree(work_dir)
        work_dir.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(work_dir))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=embed_model)
    collection = client.get_or_create_collection(name=collection_name, embedding_function=ef)

    chunk_list = list(chunks)
    total = 0
    for i in range(0, len(chunk_list), batch_size):
        batch = chunk_list[i : i + batch_size]
        collection.upsert(
            ids=[c.chunk_id for c in batch],
            documents=[c.text for c in batch],
            metadatas=[
                {
                    "file_name": c.file_name,
                    "page_number": c.page_number,
                    "chapter": c.chapter,
                    "chip_model": c.chip_model,
                }
                for c in batch
            ],
        )
        total += len(batch)

    if use_ascii_staging:
        del collection
        del client
        for item in db_dir.iterdir():
            if item.name == ".gitkeep":
                continue
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
        for item in work_dir.iterdir():
            dest = db_dir / item.name
            if item.is_dir():
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)

    return total


def ingest_directory(
    docs_dir: Path,
    db_dir: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
    embed_model: str = DEFAULT_EMBED_MODEL,
) -> int:
    """Parse all PDFs in docs_dir and ingest them into ChromaDB at db_dir."""
    pdf_files = sorted(docs_dir.glob("*.pdf"))
    if not pdf_files:
        print(f"[INFO] No PDF files found in {docs_dir}. Place STM32 PDFs there first.")
        return 0

    all_chunks: List[ManualChunk] = []
    for pdf_path in pdf_files:
        print(f"[PARSE] {pdf_path.name} ...")
        chunks = extract_pdf_chunks(pdf_path, chunk_size=chunk_size, overlap=overlap)
        print(f"        -> {len(chunks)} chunks")
        all_chunks.extend(chunks)

    if not all_chunks:
        return 0

    print(f"[INGEST] Writing {len(all_chunks)} chunks to {db_dir} using {embed_model} ...")
    written = ingest_chunks_to_chroma(all_chunks, db_dir=db_dir, embed_model=embed_model)
    print(f"[DONE] Indexed {written} chunks.")
    return written


def main(argv: Optional[List[str]] = None) -> int:
    base_dir = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Ingest STM32 PDF manuals into ChromaDB.")
    parser.add_argument("--docs-dir", type=Path, default=base_dir / "docs_raw")
    parser.add_argument("--db-dir", type=Path, default=base_dir / "knowledge_db")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP)
    parser.add_argument(
        "--embed-model",
        type=str,
        default=os.environ.get("STM32_EMBED_MODEL", DEFAULT_EMBED_MODEL),
    )
    args = parser.parse_args(argv)

    ingest_directory(
        docs_dir=args.docs_dir,
        db_dir=args.db_dir,
        chunk_size=args.chunk_size,
        overlap=args.overlap,
        embed_model=args.embed_model,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
