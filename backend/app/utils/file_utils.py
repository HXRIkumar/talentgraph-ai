"""File utility helpers — upload and delete."""

import os

from app.config import settings


def save_upload_file(content: bytes, filename: str) -> str:
    """Save file content to the upload directory and return the file path."""
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_path = os.path.join(settings.UPLOAD_DIR, filename)
    with open(file_path, "wb") as f:
        f.write(content)
    return file_path


def delete_file(file_path: str) -> None:
    """Delete a file from disk, ignoring if it doesn't exist."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except OSError:
        pass


def get_file_extension(filename: str) -> str:
    """Get the file extension (lowercase, without dot)."""
    _, ext = os.path.splitext(filename)
    return ext.lower().lstrip(".")


# Every PDF begins with this signature (PDF 1.7 §7.5.2). An extension and a
# client-supplied Content-Type are both trivially forged, so the bytes decide.
PDF_MAGIC = b"%PDF-"


def validate_pdf(content: bytes) -> bool:
    """Check that the file's own bytes identify it as a PDF.

    The signature is required at offset 0. Readers tolerate leading junk, but
    accepting it here would let any file smuggle a PDF header into its first
    kilobyte and pass.

    Args:
        content: The uploaded file's bytes.

    Returns:
        True if the content starts with the PDF signature.
    """
    return content.startswith(PDF_MAGIC)


def max_upload_bytes() -> int:
    """Configured upload ceiling in bytes (`MAX_FILE_SIZE_MB`)."""
    return settings.MAX_FILE_SIZE_MB * 1024 * 1024
