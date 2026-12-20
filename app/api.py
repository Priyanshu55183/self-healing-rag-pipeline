"""
Self-Healing RAG Pipeline — FastAPI REST Endpoint.

Provides a REST API for programmatic access to the pipeline.
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.graph import SelfHealingRAGPipeline
from src.vectorstore.store_manager import VectorStoreManager


# ─────────────────────────────────────────
# App Setup
# ─────────────────────────────────────────
app = FastAPI(
    title="Self-Healing RAG Pipeline API",
    description="An AI pipeline that checks its own answers and fixes mistakes automatically",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
store_manager = VectorStoreManager()
pipeline = SelfHealingRAGPipeline(store=store_manager.store)


# ─────────────────────────────────────────
# Models
# ─────────────────────────────────────────
class QueryRequest(BaseModel):
    question: str
    max_retries: Optional[int] = None


class QueryResponse(BaseModel):
    answer: str
    question: str
    total_time_ms: float
    sources: list[dict]
    metrics: dict


class IngestTextRequest(BaseModel):
    text: str
    source: str = "api_input"


class IngestResponse(BaseModel):
    chunks_stored: int
    message: str


# ─────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "name": "Self-Healing RAG Pipeline API",
        "version": "1.0.0",
        "status": "running",
    }


@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Ask a question to the self-healing RAG pipeline."""
    try:
        result = await asyncio.to_thread(pipeline.run, request.question)
        return QueryResponse(
            answer=result["answer"],
            question=result["question"],
            total_time_ms=result["total_time_ms"],
            sources=result.get("sources", []),
            metrics=result.get("metrics", {}),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest/text", response_model=IngestResponse)
async def ingest_text(request: IngestTextRequest):
    """Ingest raw text into the knowledge base."""
    try:
        chunks = await asyncio.to_thread(
            store_manager.ingest_text, request.text, source=request.source
        )
        return IngestResponse(
            chunks_stored=chunks,
            message=f"Successfully ingested text into {chunks} chunks",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest/file", response_model=IngestResponse)
async def ingest_file(file: UploadFile = File(...)):
    """Upload and ingest a document file."""
    try:
        filename = Path(file.filename or "upload.txt").name
        temp_path = PROJECT_ROOT / "data" / "raw" / filename
        temp_path.parent.mkdir(parents=True, exist_ok=True)

        content = await file.read()
        temp_path.write_bytes(content)

        chunks = await asyncio.to_thread(store_manager.ingest_file, str(temp_path))
        return IngestResponse(
            chunks_stored=chunks,
            message=f"Successfully ingested {filename} into {chunks} chunks",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get knowledge base statistics."""
    return await asyncio.to_thread(store_manager.get_stats)


@app.delete("/reset")
async def reset_store():
    """Reset the entire knowledge base."""
    await asyncio.to_thread(store_manager.reset)
    return {"message": "Knowledge base reset successfully"}


# ─────────────────────────────────────────
# Run
# ─────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
