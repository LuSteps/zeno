"""
api/routers/index.py
---------------------
POST /index  – trigger the full indexing pipeline in the background.
"""

import logging
from fastapi import APIRouter, BackgroundTasks, HTTPException

from api.schemas import IndexResponse
from ingestion.drive_loader import download_all
from ingestion.document_processor import load_pdfs, chunk_documents
from vectorstore.pinecone_store import build_records, upsert_records
from config import DATA_DIR

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/index", tags=["Indexing"])

# Simple flag so we don't accidentally kick off two runs at once
_indexing_running = False


def _run_indexing() -> int:
    global _indexing_running
    _indexing_running = True
    try:
        download_all(dest_dir=DATA_DIR)
        documents = load_pdfs(DATA_DIR)
        chunks = chunk_documents(documents)
        records = build_records(chunks)
        upsert_records(records)
        logger.info("Indexing complete – %d records.", len(records))
        return len(records)
    finally:
        _indexing_running = False


@router.post("", response_model=IndexResponse, summary="Trigger indexing pipeline")
async def trigger_index(background_tasks: BackgroundTasks):
    """
    Download PDFs from Google Drive, chunk them, embed and upsert into Pinecone.

    The job runs in the background so the endpoint returns immediately.
    """
    if _indexing_running:
        raise HTTPException(status_code=409, detail="Indexing already in progress.")

    background_tasks.add_task(_run_indexing)
    return IndexResponse(
        message="Indexing started in the background.",
        records_upserted=0,
    )
