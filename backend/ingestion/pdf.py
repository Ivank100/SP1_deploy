"""This file extracts text and page structure from lecture PDFs.
It prepares PDF content so later steps can chunk, embed, and cite it correctly."""


# src/pdf_utils.py
from __future__ import annotations

from collections import defaultdict
import inspect
import os
from pathlib import Path
from typing import List, Tuple

# Docling gives the best results (layout, tables, OCR) but needs PyTorch and a lot of RAM.
# Without it (requirements-lite.txt) a small pure-Python reader is used instead.
try:
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    DOCLING_AVAILABLE = True
except ImportError:
    DOCLING_AVAILABLE = False

USE_DOCLING = DOCLING_AVAILABLE and os.getenv("DOCUMENT_PARSER", "auto").strip().lower() != "lite"

_converter_no_ocr: DocumentConverter | None = None
_converter_ocr: DocumentConverter | None = None


def _get_converter(ocr: bool = False) -> DocumentConverter:
    global _converter_no_ocr, _converter_ocr
    if not ocr:
        if _converter_no_ocr is None:
            _converter_no_ocr = _build_converter(do_ocr=False)
        return _converter_no_ocr
    else:
        if _converter_ocr is None:
            _converter_ocr = _build_converter(do_ocr=True)
        return _converter_ocr


def _build_converter(do_ocr: bool) -> DocumentConverter:
    pdf_options = PdfPipelineOptions(do_ocr=do_ocr)
    init_params = inspect.signature(DocumentConverter.__init__).parameters

    if "format_options" in init_params:
        return DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_options)
            }
        )

    return DocumentConverter(pipeline_options=pdf_options)


def extract_text_from_pdf(path: str) -> str:
    """Legacy function: extract all text without page tracking."""
    if not USE_DOCLING:
        return "\n\n".join(text for text, _ in _lite_extract_pages(path))
    result = _get_converter(ocr=False).convert(path)
    return result.document.export_to_text()


def _lite_extract_pages(path: str) -> List[Tuple[str, int]]:
    """Lightweight text extraction: pypdf for PDF, python-docx for DOCX (no OCR)."""
    suffix = Path(path).suffix.lower()
    if suffix == ".docx":
        import docx

        document = docx.Document(path)
        parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    parts.append(" | ".join(cells))
        # DOCX files have no fixed pages, so everything is cited as page 1.
        return [("\n".join(parts), 1)] if parts else []

    from pypdf import PdfReader

    reader = PdfReader(path)
    pages = []
    for page_no, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((text, page_no))
    return pages


def _extract_pages_from_doc(doc) -> dict:
    pages_text: dict[int, list[str]] = defaultdict(list)
    for item in doc.texts:
        if item.prov:
            page_no = item.prov[0].page_no
            text = item.text.strip()
            if text:
                pages_text[page_no].append(text)
    for table in doc.tables:
        if table.prov:
            page_no = table.prov[0].page_no
            try:
                table_md = table.export_to_markdown()
                if table_md.strip():
                    pages_text[page_no].append(table_md)
            except Exception:
                pass
    return pages_text


def extract_text_with_pages(path: str) -> List[Tuple[str, int]]:
    """
    Extract text from a PDF or DOCX file with page number tracking.
    Tries native text extraction first; falls back to OCR if no text found.

    Returns:
        List of (text, page_number) tuples, one entry per page that has content.
    """
    if not USE_DOCLING:
        return _lite_extract_pages(path)

    doc = _get_converter(ocr=False).convert(path).document
    pages_text = _extract_pages_from_doc(doc)

    if not pages_text:
        doc = _get_converter(ocr=True).convert(path).document
        pages_text = _extract_pages_from_doc(doc)

    return [
        ("\n".join(texts), page_no)
        for page_no, texts in sorted(pages_text.items())
        if texts
    ]


def chunk_text(text: str, max_chars: int = 1500, overlap: int = 200) -> List[str]:
    """Legacy function: chunk text without page tracking."""
    chunks = []
    start = 0

    if max_chars <= 0:
        raise ValueError("max_chars must be > 0")
    if overlap >= max_chars:
        raise ValueError("overlap must be < max_chars")

    while start < len(text):
        end = min(len(text), start + max_chars)
        chunks.append(text[start:end])

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def chunk_text_with_pages(text_pages: List[Tuple[str, int]],
                          max_chars: int = 900,
                          overlap: int = 120) -> List[Tuple[str, int]]:
    """
    Chunk text from multiple pages, preserving page numbers.

    Chunks within each page independently so that every chunk is labeled
    with the page it actually came from.

    Args:
        text_pages: List of (text, page_number) tuples
        max_chars: Maximum characters per chunk
        overlap: Overlap between consecutive chunks within the same page

    Returns:
        List of (chunk_text, page_number) tuples.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be > 0")
    if overlap >= max_chars:
        raise ValueError("overlap must be < max_chars")

    chunks = []

    for text, page_num in text_pages:
        text = text.strip()
        if not text:
            continue

        if len(text) <= max_chars:
            chunks.append((text, page_num))
        else:
            start = 0
            while start < len(text):
                end = min(len(text), start + max_chars)
                chunks.append((text[start:end].strip(), page_num))
                if end >= len(text):
                    break
                start = end - overlap

    return chunks
