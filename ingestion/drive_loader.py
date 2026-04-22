"""
ingestion/drive_loader.py
--------------------------
Handles all interactions with Google Drive:
  - authenticating with a service account
  - listing files inside a folder
  - downloading files to the local DATA_DIR
"""

import io
import os
import logging

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from config import FOLDER_ID, CREDENTIALS_FILE, DATA_DIR

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def _get_service():
    """Return an authenticated Google Drive service client."""
    creds = service_account.Credentials.from_service_account_file(
        CREDENTIALS_FILE, scopes=SCOPES
    )
    return build("drive", "v3", credentials=creds)


def list_files(folder_id: str = FOLDER_ID) -> list[dict]:
    """
    List all non-trashed files in *folder_id*.

    Returns a list of dicts with keys: id, name, mimeType.
    """
    service = _get_service()
    results = service.files().list(
        q=f"'{folder_id}' in parents and trashed=false",
        fields="files(id, name, mimeType)",
    ).execute()

    files = results.get("files", [])
    if not files:
        logger.warning("No files found in folder %s.", folder_id)
    else:
        for f in files:
            logger.info("Found: %s  [%s]", f["name"], f["mimeType"])

    return files


def download_file(file_id: str, file_name: str, dest_dir: str = DATA_DIR) -> str:
    """
    Download a single Drive file into *dest_dir*.

    Returns the local file path.
    """
    os.makedirs(dest_dir, exist_ok=True)
    service = _get_service()

    request = service.files().get_media(fileId=file_id)
    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)

    done = False
    while not done:
        _, done = downloader.next_chunk()

    file_path = os.path.join(dest_dir, file_name)
    with open(file_path, "wb") as fh:
        fh.write(buffer.getvalue())

    logger.info("Downloaded → %s", file_path)
    return file_path


def download_all(folder_id: str = FOLDER_ID, dest_dir: str = DATA_DIR) -> list[str]:
    """
    Convenience wrapper: list + download every file in the folder.

    Returns the list of local file paths.
    """
    files = list_files(folder_id)
    paths = [download_file(f["id"], f["name"], dest_dir) for f in files]
    return paths
