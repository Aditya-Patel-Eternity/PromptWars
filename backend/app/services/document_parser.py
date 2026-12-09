"""Lightweight input validation and normalization for uploads and pasted text."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

from fastapi import HTTPException

from app.core.config import Settings

EXTENSION_TO_MIME: dict[str, str] = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


@dataclass(frozen=True)
class ParsedDocumentInput:
    """Validated temporary input passed into Gemini and the verifier."""

    mode: Literal["file", "text"]
    mime_type: Optional[str]
    file_bytes: Optional[bytes]
    raw_text: Optional[str]
    preview_text: Optional[str]


def _has_valid_magic_bytes(data: bytes, mime_type: str) -> bool:
    """Check basic file header signatures so corrupted or spoofed files fail fast."""
    if mime_type == "application/pdf":
        return data.lstrip().startswith(b"%PDF")
    if mime_type == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if mime_type == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if mime_type == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def validate_and_prepare_input(
    *,
    file_bytes: Optional[bytes],
    filename: Optional[str],
    content_type: Optional[str],
    raw_text: Optional[str],
    settings: Settings,
) -> ParsedDocumentInput:
    """Validate uploaded file or pasted text against size, MIME, and magic-byte rules."""
    cleaned_text = (raw_text or "").strip()

    if file_bytes is not None and len(file_bytes) > 0:
        if len(file_bytes) > settings.max_file_size_bytes:
            max_mb = settings.max_file_size_bytes // (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds the {max_mb} MB limit. Please upload a smaller image or PDF.",
            )

        resolved_mime = (content_type or "").split(";")[0].strip().lower()
        if resolved_mime not in settings.allowed_mime_types and filename:
            resolved_mime = EXTENSION_TO_MIME.get(Path(filename).suffix.lower(), "")

        if resolved_mime not in settings.allowed_mime_types:
            raise HTTPException(
                status_code=415,
                detail="Unsupported file type. Allowed formats: JPG, PNG, WEBP, and PDF.",
            )

        if not _has_valid_magic_bytes(file_bytes, resolved_mime):
            raise HTTPException(
                status_code=400,
                detail="The uploaded file appears corrupted or does not match its file type.",
            )

        return ParsedDocumentInput(
            mode="file",
            mime_type=resolved_mime,
            file_bytes=file_bytes,
            raw_text=None,
            preview_text=f"Uploaded file: {filename or 'document'} ({resolved_mime})",
        )

    if cleaned_text:
        if len(cleaned_text) > settings.max_text_length:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Pasted text exceeds {settings.max_text_length:,} characters. "
                    "Please trim unrelated pages before analyzing."
                ),
            )

        return ParsedDocumentInput(
            mode="text",
            mime_type=None,
            file_bytes=None,
            raw_text=cleaned_text,
            preview_text=cleaned_text,
        )

    raise HTTPException(
        status_code=400,
        detail="Please upload an image/PDF or paste document text to analyze.",
    )
