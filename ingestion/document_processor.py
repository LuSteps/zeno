"""
ingestion/document_processor.py
---------------------------------
Loads PDF files from a directory and splits them into overlapping chunks
ready for embedding.
"""

import os
import logging
from typing import List

from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

from config import DATA_DIR, CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger(__name__)


def load_pdfs(data_dir: str = DATA_DIR) -> List[Document]:
    """
    Load every *.pdf in *data_dir* and attach the filename as metadata.

    Returns a flat list of LangChain Document objects (one per page).
    """
    documents: List[Document] = []

    for filename in os.listdir(data_dir):
        if not filename.endswith(".pdf"):
            continue

        file_path = os.path.join(data_dir, filename)
        loader = PyPDFLoader(file_path)
        docs = loader.load()

        for doc in docs:
            doc.metadata["source"] = filename

        documents.extend(docs)
        logger.info("Loaded %d pages from %s", len(docs), filename)

    logger.info("Total pages loaded: %d", len(documents))
    return documents


def chunk_documents(
    documents: List[Document],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> List[Document]:
    """
    Split *documents* into overlapping text chunks.

    Returns a list of smaller Document objects.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split_documents(documents)
    logger.info("Created %d chunks from %d pages.", len(chunks), len(documents))
    return chunks
