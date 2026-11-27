"""CV parsing utilities supporting PDF, DOCX, and plain text files."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree


class CVParseError(ValueError):
    """Raised when an uploaded CV cannot be decoded into readable text."""


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Extract normalized text from a PDF, DOCX, or TXT CV payload."""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _extract_pdf(content)
    if ext == ".docx":
        return _extract_docx(content)
    if ext in {".txt", ".md"}:
        text = content.decode("utf-8", errors="replace").strip()
        if not text:
            raise CVParseError("Le fichier texte est vide.")
        return text
    raise CVParseError(
        f"Format non supporté ({ext}). Formats acceptés : .pdf, .docx, .txt"
    )


def _extract_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise CVParseError(
            "La bibliothèque 'pypdf' est requise pour lire les fichiers PDF."
        ) from exc

    try:
        reader = PdfReader(io.BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(part.strip() for part in pages if part.strip()).strip()
    except Exception as exc:
        raise CVParseError(f"Impossible de lire le PDF : {exc}") from exc

    if not text:
        raise CVParseError("Aucun texte lisible n'a été extrait du PDF.")
    return text


def _extract_docx(content: bytes) -> str:
    """Extract text from .docx using python-docx if available, else XML zipfile fallback."""
    try:
        from docx import Document  # type: ignore

        doc = Document(io.BytesIO(content))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))
        text = "\n".join(paragraphs).strip()
        if text:
            return text
    except ImportError:
        pass
    except Exception as exc:
        raise CVParseError(f"Impossible de lire le fichier Word (.docx) : {exc}") from exc

    # Standard-library fallback for OOXML .docx archives
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise CVParseError("Archive .docx invalide (word/document.xml absent).")
            xml_bytes = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml_bytes)
        paragraphs = []
        for para in root.iter():
            if para.tag.endswith("}p"):
                chunks = [
                    node.text
                    for node in para.iter()
                    if node.tag.endswith("}t") and node.text
                ]
                line = "".join(chunks).strip()
                if line:
                    paragraphs.append(line)
        text = "\n".join(paragraphs).strip()
    except CVParseError:
        raise
    except Exception as exc:
        raise CVParseError(f"Erreur d'extraction .docx : {exc}") from exc

    if not text:
        raise CVParseError("Aucun texte lisible n'a été extrait du fichier .docx.")
    return text
