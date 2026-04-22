"""
config.py
---------
Centralized configuration for the RAG pipeline.
Loads all environment variables and constants in one place.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Google ──────────────────────────────────────────────────────────────────
FOLDER_ID: str = os.getenv("FOLDER_ID", "")
GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
CREDENTIALS_FILE: str = "credentials.json"

# ── Pinecone ─────────────────────────────────────────────────────────────────
PINECONE_API_KEY: str = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX_HOST: str = os.getenv("PINECONE_INDEX_HOST", "")
PINECONE_NAMESPACE: str = "zeno"

# ── Local storage ─────────────────────────────────────────────────────────────
DATA_DIR: str = "./data/drive_pdf"

# ── Chunking ──────────────────────────────────────────────────────────────────
CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 100

# ── Retrieval ─────────────────────────────────────────────────────────────────
TOP_K: int = 10

# ── Models ────────────────────────────────────────────────────────────────────
EMBEDDING_MODEL: str = "models/gemini-embedding-001"
LLM_MODEL: str = "gemini-2.5-flash"

# ── Source mapping ────────────────────────────────────────────────────────────
# Maps each PDF filename → (short id prefix, category tag used in Pinecone)
SOURCE_MAPPING: dict[str, dict] = {
    "CV_Dennis Lim Kam Ho.pdf": {"abbrev": "cvden", "category": "cv"},
    "BINUS - Diploma Supplement.pdf": {"abbrev": "bindi", "category": "portfolio"},
    "LinkedInProfile.pdf": {"abbrev": "linke", "category": "cv"},
}
