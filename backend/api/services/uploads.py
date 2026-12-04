"""This file contains API-facing service helpers for uploads flows.
It keeps route handlers smaller by moving shared non-router logic out of endpoint functions."""


from ...core.config import MAX_UPLOAD_MB

MAX_FILE_SIZE = MAX_UPLOAD_MB * 1024 * 1024
DOCUMENT_EXTENSIONS = {".pdf", ".docx"}
PDF_EXTENSIONS = {".pdf"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a"}
SLIDE_EXTENSIONS = {".pptx", ".ppt"}



def ensure_audio_supported(file_ext: str) -> None:
    """Reject audio uploads when this server cannot transcribe them (lite install)."""
    from fastapi import HTTPException, status

    from ...ingestion.audio import AUDIO_ENABLED

    if file_ext in AUDIO_EXTENSIONS and not AUDIO_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio lectures are turned off on this demo server. Upload a PDF, DOCX or PPTX instead.",
        )
