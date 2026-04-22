"""
api/schemas.py
--------------
Pydantic models for all API request and response bodies.
Keeping schemas in one place makes it easy to version the API later.
"""

from pydantic import BaseModel, Field


# ── /query ─────────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, example="Who is Dennis?")
    top_k: int = Field(10, ge=1, le=50, description="Number of chunks to retrieve")


class SearchHit(BaseModel):
    id: str
    score: float
    category: str
    text: str


class QueryResponse(BaseModel):
    question: str
    answer: str
    hits: list[SearchHit]


# ── /index ─────────────────────────────────────────────────────────────────────

class IndexResponse(BaseModel):
    message: str
    records_upserted: int


# ── Health ─────────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "ok"
