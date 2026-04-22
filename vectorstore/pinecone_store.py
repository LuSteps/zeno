"""
vectorstore/pinecone_store.py
------------------------------
Handles embedding and upsert/search operations against Pinecone.

Design notes
------------
* Records are built from LangChain Document chunks.
* Short IDs are derived from the SOURCE_MAPPING in config.py so that
  records remain human-readable and stable across re-runs (as long as
  chunk ordering does not change).
* Batch size of 96 stays safely below Pinecone's recommended limit of 100.
"""

import logging
from typing import List

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain.schema import Document
from pinecone import Pinecone

from config import (
    GOOGLE_API_KEY,
    PINECONE_API_KEY,
    PINECONE_INDEX_HOST,
    PINECONE_NAMESPACE,
    EMBEDDING_MODEL,
    SOURCE_MAPPING,
    TOP_K,
)

logger = logging.getLogger(__name__)

# ── Singleton clients (initialised lazily) ────────────────────────────────────
_embedding_model: GoogleGenerativeAIEmbeddings | None = None
_pinecone_index = None


def _get_embedding_model() -> GoogleGenerativeAIEmbeddings:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = GoogleGenerativeAIEmbeddings(
            model=EMBEDDING_MODEL, google_api_key=GOOGLE_API_KEY
        )
    return _embedding_model


def _get_index():
    global _pinecone_index
    if _pinecone_index is None:
        pc = Pinecone(api_key=PINECONE_API_KEY)
        _pinecone_index = pc.Index(host=PINECONE_INDEX_HOST)
    return _pinecone_index


# ── Public helpers ─────────────────────────────────────────────────────────────

def build_records(chunks: List[Document]) -> list[dict]:
    """
    Convert a list of Document chunks into Pinecone-ready record dicts.

    Each record has: id, text, category.
    """
    records = []
    for i, chunk in enumerate(chunks):
        source = chunk.metadata.get("source", "unknown.pdf")
        info = SOURCE_MAPPING.get(source, {"abbrev": "unknw", "category": "unknown"})

        records.append({
            "id": f"{info['abbrev']}{i:03d}",
            "text": chunk.page_content,
            "category": info["category"],
        })

    logger.info("Built %d records.", len(records))
    return records


def upsert_records(
    records: list[dict],
    namespace: str = PINECONE_NAMESPACE,
    batch_size: int = 96,
) -> None:
    """Upsert *records* into Pinecone in batches."""
    index = _get_index()

    for start in range(0, len(records), batch_size):
        batch = records[start : start + batch_size]
        index.upsert_records(namespace, batch)
        logger.info("Upserted batch %d–%d.", start, start + len(batch) - 1)

    logger.info("Total upserted: %d records.", len(records))


def search(query: str, top_k: int = TOP_K, namespace: str = PINECONE_NAMESPACE) -> dict:
    """
    Search the Pinecone index for documents relevant to *query*.

    Returns the raw Pinecone search response.
    """
    index = _get_index()
    results = index.search(
        namespace=namespace,
        query={"top_k": top_k, "inputs": {"text": query}},
    )
    return results


def print_search_results(results: dict) -> None:
    """Pretty-print Pinecone search hits to stdout."""
    for hit in results["result"]["hits"]:
        print(
            f"id: {hit['_id']:<8} | "
            f"score: {round(hit['_score'], 2):<5} | "
            f"category: {hit['fields']['category']:<12} | "
            f"text: {hit['fields']['text'][:80]}"
        )
