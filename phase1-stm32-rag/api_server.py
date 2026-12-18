"""Lightweight local FastAPI + CORS server for direct ChromaDB vector search.

Run locally:
    uvicorn api_server:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from mcp_server import (
    _resolve_matching_chip_models,
    get_chroma_collection,
    summarize_manuals_from_collection,
)

app = FastAPI(title="STM32 Local RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    chip_model: str = ""
    top_k: int = Field(default=5, ge=1, le=15)


@app.get("/health")
def health() -> Dict[str, Any]:
    col = get_chroma_collection()
    return {
        "status": "ok",
        "summary": summarize_manuals_from_collection(col),
    }


@app.post("/search")
def search(req: SearchRequest) -> Dict[str, Any]:
    try:
        col = get_chroma_collection()
        kwargs: Dict[str, Any] = {
            "query_texts": [req.query.strip()],
            "n_results": req.top_k,
        }
        if req.chip_model.strip():
            matched = _resolve_matching_chip_models(col, req.chip_model)
            kwargs["where"] = (
                {"chip_model": matched[0]}
                if len(matched) == 1
                else {"chip_model": {"$in": matched}}
            )

        res = col.query(**kwargs)
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        hits: List[Dict[str, Any]] = []
        for idx, (doc, meta) in enumerate(zip(docs, metas)):
            meta = meta or {}
            hits.append(
                {
                    "file_name": str(meta.get("file_name", "unknown.pdf")),
                    "chip_model": str(meta.get("chip_model", "STM32")),
                    "chapter": re.sub(r"\s+", " ", str(meta.get("chapter", "Unknown"))).strip(),
                    "page_number": int(meta.get("page_number", 0) or 0),
                    "content": str(doc or "").strip(),
                    "distance": round(float(dists[idx]), 4) if idx < len(dists) else None,
                }
            )
        return {"query": req.query, "hits": hits}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
