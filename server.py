"""
server.py
---------
Uvicorn entry point.

Run locally:
    python server.py

Or via uvicorn directly (recommended for production):
    uvicorn server:app --host 0.0.0.0 --port 8000 --workers 2
"""

import uvicorn
from api.app import app  # re-export so `uvicorn server:app` works

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,      # hot-reload in development – remove in prod
        log_level="info",
    )
