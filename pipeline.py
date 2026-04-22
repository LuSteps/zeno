"""
pipeline.py
-----------
High-level orchestrator.  Import and call the two public functions:

    run_indexing()  – download PDFs, chunk, embed, upsert to Pinecone
    run_query(q)    – retrieve from Pinecone, generate answer with Gemini

These are the only entry-points the rest of your application needs to know.
"""

import logging

from ingestion.drive_loader import download_all
from ingestion.document_processor import load_pdfs, chunk_documents
from vectorstore.pinecone_store import build_records, upsert_records, search
from generation.llm_chain import generate
from config import DATA_DIR

logger = logging.getLogger(__name__)


def run_indexing(data_dir: str = DATA_DIR) -> None:
    """
    Full indexing pipeline:
      1. Download PDFs from Google Drive → data_dir
      2. Load & chunk the PDFs
      3. Build Pinecone records and upsert them
    """
    logger.info("=== INDEXING PIPELINE START ===")

    # 1 – Download
    logger.info("Step 1/3 – Downloading files from Google Drive …")
    download_all(dest_dir=data_dir)

    # 2 – Load & chunk
    logger.info("Step 2/3 – Loading and chunking PDFs …")
    documents = load_pdfs(data_dir)
    chunks = chunk_documents(documents)

    # 3 – Embed & upsert
    logger.info("Step 3/3 – Building records and upserting to Pinecone …")
    records = build_records(chunks)
    upsert_records(records)

    logger.info("=== INDEXING PIPELINE COMPLETE (%d records) ===", len(records))


def run_query(question: str) -> str:
    """
    Query pipeline:
      1. Search Pinecone for relevant chunks
      2. Pass results + question to the LLM
      3. Return the generated answer

    Args:
        question: Natural-language question about Dennis.

    Returns:
        The LLM's answer string.
    """
    logger.info("Query: %s", question)

    results = search(question)
    answer = generate(question, results)

    logger.info("Answer generated.")
    return answer
