# Zeno API

A **Retrieval-Augmented Generation (RAG)** API that answers natural-language questions about Dennis by searching his personal documents — CV, diploma supplement, and LinkedIn profile — then generating a grounded answer with Google Gemini.

Built with **FastAPI**, **LangChain**, **Pinecone**, and **Gemini**.

---

## Table of Contents

- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Server](#running-the-server)
- [API Reference](#api-reference)
- [Adding New Documents](#adding-new-documents)
- [Tech Stack](#tech-stack)

---

## How It Works

The system has two main flows:

### 1. Indexing Pipeline

```
Google Drive Folder
       │
       ▼
  drive_loader          – downloads PDFs to ./data_pdf/
       │
       ▼
 document_processor     – loads pages with PyPDF, splits into 500-char chunks
       │
       ▼
  pinecone_store        – embeds chunks via Gemini, upserts into Pinecone
```

### 2. Query Pipeline

```
User Question
      │
      ▼
 pinecone_store         – embeds question, retrieves top-K relevant chunks
      │
      ▼
  llm_chain             – passes question + chunks into a Gemini prompt
      │
      ▼
 Grounded Answer
```

The LLM is instructed to answer **only** from the retrieved chunks. If the answer isn't in the documents, it says so — no hallucination.

---

## Project Structure

```
rag_project/
│
├── server.py                        # Uvicorn entry point
├── pipeline.py                      # High-level orchestrator functions
├── config.py                        # All env vars & constants in one place
├── requirements.txt
├── .env.example                     # Template for environment variables
│
├── api/
│   ├── app.py                       # FastAPI app factory + CORS + router registration
│   ├── schemas.py                   # Pydantic request/response models
│   └── routers/
│       ├── index.py                 # POST /index
│       └── query.py                 # POST /query
│
├── ingestion/
│   ├── drive_loader.py              # Google Drive auth, list, download
│   └── document_processor.py       # PDF loading + text chunking
│
├── vectorstore/
│   └── pinecone_store.py            # Embed, upsert, and search via Pinecone
│
└── generation/
    └── llm_chain.py                 # Prompt template + Gemini LLM chain
```

---

## Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.11+ | Uses `X \| Y` union type hints |
| Google Cloud project | For Gemini API + Drive API access |
| Google service account | With Drive read access; key saved as `credentials.json` |
| Pinecone account | Free tier works; needs an index with integrated embedding |

---

## Installation

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd rag_project

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Configuration

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

Then edit `.env`:

```env
# Google Drive folder ID (from the URL: drive.google.com/drive/folders/<FOLDER_ID>)
FOLDER_ID=your_google_drive_folder_id

# Google API key with Gemini enabled
GOOGLE_API_KEY=your_google_api_key

# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_HOST=your_pinecone_index_host
```

Also place your Google service account key file at the project root:

```
rag_project/
└── credentials.json     ← service account key (never commit this)
```

> **Security note:** Both `.env` and `credentials.json` are in `.gitignore` and must never be committed to version control.

### Tunable constants (`config.py`)

| Constant | Default | Description |
|---|---|---|
| `CHUNK_SIZE` | `500` | Max characters per text chunk |
| `CHUNK_OVERLAP` | `100` | Overlap between consecutive chunks |
| `TOP_K` | `10` | Number of chunks retrieved per query |
| `PINECONE_NAMESPACE` | `"zeno"` | Pinecone namespace for all records |
| `EMBEDDING_MODEL` | `models/gemini-embedding-001` | Gemini embedding model |
| `LLM_MODEL` | `gemini-2.5-flash` | Gemini generative model |

---

## Running the Server

```bash
python server.py
```

The API will be available at `http://localhost:8000`.

For **production**, run with multiple workers and disable auto-reload:

```bash
uvicorn server:app --host 0.0.0.0 --port 8000 --workers 4
```

Interactive Swagger docs are auto-generated at:

```
http://localhost:8000/docs
```

---

## API Reference

### `GET /health`

Liveness probe. Returns `200 OK` if the server is running.

**Response**
```json
{ "status": "ok" }
```

---

### `POST /index`

Triggers the full indexing pipeline as a **background task**: download PDFs from Google Drive → chunk → embed → upsert into Pinecone.

The endpoint returns immediately with `200`; the job runs in the background. If indexing is already in progress, returns `409 Conflict`.

**Response**
```json
{
  "message": "Indexing started in the background.",
  "records_upserted": 0
}
```

**Error responses**

| Status | Meaning |
|---|---|
| `409` | Indexing job is already running |

---

### `POST /query`

Retrieves the most relevant document chunks for the given question and uses Gemini to generate a grounded answer.

**Request body**

```json
{
  "question": "What is Dennis's educational background?",
  "top_k": 10
}
```

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `question` | string | ✅ | — | Natural-language question |
| `top_k` | integer | ❌ | `10` | Number of chunks to retrieve (1–50) |

**Response**

```json
{
  "question": "What is Dennis's educational background?",
  "answer": "Dennis studied Computer Science at BINUS University...",
  "hits": [
    {
      "id": "bindi003",
      "score": 0.9142,
      "category": "portfolio",
      "text": "BINUS University, Bachelor of Computer Science..."
    }
  ]
}
```

| Field | Description |
|---|---|
| `question` | Echo of the original question |
| `answer` | Gemini-generated answer grounded in the retrieved chunks |
| `hits` | List of Pinecone chunks that informed the answer |
| `hits[].id` | Unique record ID (format: `<abbrev><index>`) |
| `hits[].score` | Semantic similarity score (0–1, higher is better) |
| `hits[].category` | Document category (`cv` or `portfolio`) |
| `hits[].text` | Raw text of the retrieved chunk |

**Error responses**

| Status | Meaning |
|---|---|
| `422` | Validation error (e.g. empty question) |
| `502` | Pinecone or Gemini upstream error |

---

## Adding New Documents

1. Upload the PDF to the Google Drive folder.

2. Add an entry to `SOURCE_MAPPING` in `config.py`:

```python
SOURCE_MAPPING = {
    # existing entries ...
    "YourNewFile.pdf": {"abbrev": "mynew", "category": "cv"},
}
```

- `abbrev` — 5-character prefix used to build Pinecone record IDs (must be unique).
- `category` — free-form tag returned in query hits (e.g. `"cv"`, `"portfolio"`, `"cert"`).

3. Re-trigger indexing:

```bash
curl -X POST http://localhost:8000/index
```

---

## Tech Stack

| Layer | Library |
|---|---|
| API framework | [FastAPI](https://fastapi.tiangolo.com) + [Uvicorn](https://www.uvicorn.org) |
| Data validation | [Pydantic v2](https://docs.pydantic.dev) |
| PDF loading | [LangChain PyPDFLoader](https://python.langchain.com) |
| Text splitting | [LangChain RecursiveCharacterTextSplitter](https://python.langchain.com) |
| Embedding model | [Gemini Embedding 001](https://ai.google.dev) via `langchain-google-genai` |
| Generative model | [Gemini 2.5 Flash](https://ai.google.dev) via `langchain-google-genai` |
| Vector database | [Pinecone](https://www.pinecone.io) |
| File source | [Google Drive API v3](https://developers.google.com/drive) |
| Auth | Google service account (`google-auth`) |