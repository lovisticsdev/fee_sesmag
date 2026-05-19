from pathlib import Path

import PyPDF2
from django.conf import settings
from rest_framework import serializers

PDF_SIGNATURE = b"%PDF-"
ALLOWED_CONTENT_TYPES = {"application/pdf", "application/x-pdf"}


def validate_pdf_upload(file_obj) -> None:
    """Validate uploaded PDFs server-side before they are persisted."""
    name = getattr(file_obj, "name", "") or ""
    suffix = Path(name).suffix.lower()
    if suffix != ".pdf":
        raise serializers.ValidationError("Only PDF files are supported.")

    size = getattr(file_obj, "size", 0) or 0
    if size <= 0:
        raise serializers.ValidationError("Uploaded file is empty.")
    if size > settings.MAX_UPLOAD_SIZE_BYTES:
        limit_mb = settings.MAX_UPLOAD_SIZE_BYTES / (1024 * 1024)
        raise serializers.ValidationError(f"PDF file is too large. Maximum allowed size is {limit_mb:.1f} MB.")

    content_type = getattr(file_obj, "content_type", "")
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise serializers.ValidationError("Uploaded file must have a PDF content type.")

    current_pos = file_obj.tell() if hasattr(file_obj, "tell") else 0
    try:
        file_obj.seek(0)
        header = file_obj.read(5)
        if header != PDF_SIGNATURE:
            raise serializers.ValidationError("Uploaded file does not appear to be a valid PDF.")

        file_obj.seek(0)
        reader = PyPDF2.PdfReader(file_obj)
        if len(reader.pages) == 0:
            raise serializers.ValidationError("PDF has no pages.")
    except PyPDF2.errors.PdfReadError as exc:
        raise serializers.ValidationError("PDF is invalid or corrupted.") from exc
    finally:
        try:
            file_obj.seek(current_pos)
        except Exception:
            pass
