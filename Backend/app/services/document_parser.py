import io
import re
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_EXTRACTED_CHARS = 14_000


def extract_reference_text(file_bytes: bytes, filename: str) -> str:
    """Extracts clean plain text from an optional PDF, DOCX, TXT, or MD file."""
    if not file_bytes:
        raise ValidationError("Uploaded file is empty.")

    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise ValidationError("Reference file exceeds the 5 MB size limit.")

    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file format '{ext}'. Allowed formats: PDF, DOCX, TXT, MD."
        )

    raw_text = ""
    try:
        if ext == ".pdf":
            reader = PdfReader(io.BytesIO(file_bytes))
            pages_text = [page.extract_text() or "" for page in reader.pages]
            raw_text = "\n\n".join(pages_text)
        elif ext == ".docx":
            doc = DocxDocument(io.BytesIO(file_bytes))
            parts: list[str] = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
            raw_text = "\n".join(parts)
        else:
            raw_text = file_bytes.decode("utf-8", errors="replace")
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(
            f"Could not extract readable text from '{filename}': {str(exc)[:140]}"
        ) from exc

    cleaned = raw_text.replace("\x00", "")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    if len(cleaned) < 20:
        raise ValidationError(
            "No readable text was found in the uploaded file (it may be a scanned image PDF)."
        )

    return cleaned[:MAX_EXTRACTED_CHARS]