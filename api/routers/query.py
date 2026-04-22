"""
api/routers/query.py
---------------------
POST /query  – retrieve relevant chunks then generate an answer.
"""

import logging
from fastapi import APIRouter, HTTPException

from api.schemas import QueryRequest, QueryResponse, SearchHit
from vectorstore.pinecone_store import search
from generation.llm_chain import generate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/query", tags=["Query"])


def _parse_hits(results: dict) -> list[SearchHit]:
    """Convert raw Pinecone hits into SearchHit schema objects."""
    hits = []
    for hit in results.get("result", {}).get("hits", []):
        hits.append(
            SearchHit(
                id=hit["_id"],
                score=round(hit["_score"], 4),
                category=hit["fields"].get("category", ""),
                text=hit["fields"].get("text", ""),
            )
        )
    return hits


@router.post("", response_model=QueryResponse, summary="Ask a question about Dennis")
async def query(body: QueryRequest):
    """
    Retrieve the most relevant document chunks from Pinecone and use Gemini
    to synthesise a grounded answer.
    """
    try:
        results = search(body.question, top_k=body.top_k)
    except Exception as exc:
        logger.exception("Pinecone search failed.")
        raise HTTPException(status_code=502, detail=f"Vector search error: {exc}")

    try:
        answer = generate(body.question, results)
    except Exception as exc:
        logger.exception("LLM generation failed.")
        raise HTTPException(status_code=502, detail=f"LLM generation error: {exc}")

    return QueryResponse(
        question=body.question,
        answer=answer,
        hits=_parse_hits(results),
    )
