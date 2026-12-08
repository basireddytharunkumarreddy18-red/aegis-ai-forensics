"""Lightweight PDF and DOCX structure inspection."""

from __future__ import annotations

import re
from collections import Counter
from io import BytesIO

import fitz
from docx import Document

from aegis.models import Evidence, FileAnalysis

EDITOR_NAMES = ("photoshop", "canva", "ilovepdf", "smallpdf", "gimp")
AMOUNT_PATTERN = re.compile(r"(?:[$₹€£]\s?\d[\d,]*(?:\.\d{1,2})?|\bINR\s?\d[\d,]*)", re.I)


def _metadata_evidence(result: FileAnalysis, metadata: dict[str, object]) -> None:
    creator = str(metadata.get("creator", "") or "")
    producer = str(metadata.get("producer", "") or "")
    combined = f"{creator} {producer}".strip()
    if combined and any(name in combined.lower() for name in EDITOR_NAMES):
        result.evidence.append(
            Evidence(
                code="DOCUMENT_EDITOR_METADATA",
                title="Document metadata references editing software",
                explanation=(
                    f"Document metadata contains '{combined}'. This may be a normal export or "
                    "conversion step and is not proof that document content was altered."
                ),
                severity="low",
                confidence="medium",
                source="metadata",
                location="Document properties",
            )
        )


def analyze_pdf(filename: str, data: bytes) -> FileAnalysis:
    result = FileAnalysis(filename=filename, file_type="PDF")
    try:
        document = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        result.warnings.append(f"The PDF could not be opened: {exc}")
        return result

    metadata = document.metadata or {}
    result.metadata = {
        "page_count": document.page_count,
        "title": metadata.get("title"),
        "author": metadata.get("author"),
        "creator": metadata.get("creator"),
        "producer": metadata.get("producer"),
        "creation_date": metadata.get("creationDate"),
        "modification_date": metadata.get("modDate"),
    }
    _metadata_evidence(result, metadata)

    page_texts: list[str] = []
    fonts: Counter[str] = Counter()
    for page_index, page in enumerate(document):
        page_texts.append(page.get_text("text"))
        try:
            for font in page.get_fonts(full=True):
                font_name = str(font[3]) if len(font) > 3 else "unknown"
                fonts[font_name] += 1
        except Exception:
            result.warnings.append(f"Could not inspect embedded fonts on page {page_index + 1}.")

    result.extracted_text = "\n\n".join(page_texts).strip()
    result.metadata["distinct_font_count"] = len(fonts)
    result.metadata["font_usage"] = dict(fonts.most_common(12))

    if len(fonts) >= 7:
        result.evidence.append(
            Evidence(
                code="PDF_FONT_DIVERSITY",
                title="High font diversity",
                explanation=(
                    f"The PDF contains {len(fonts)} distinct font names. This may be expected in "
                    "complex documents; inspect the relevant pages and fields manually."
                ),
                severity="low",
                confidence="low",
                source="document_rule",
                location="Across document pages",
            )
        )

    for page_index, text in enumerate(page_texts, start=1):
        total_count = len(re.findall(r"\btotal\b", text, flags=re.I))
        if total_count >= 3:
            result.evidence.append(
                Evidence(
                    code="PDF_REPEATED_TOTAL_LABEL",
                    title="Repeated total labels",
                    explanation=(
                        f"The text layer contains {total_count} occurrences of the word 'total'. "
                        "This rule is a weak heuristic and can be normal in invoices or statements."
                    ),
                    severity="info",
                    confidence="low",
                    source="document_rule",
                    location=f"Page {page_index}",
                )
            )
        matches = AMOUNT_PATTERN.findall(text)
        if matches:
            result.metadata.setdefault("detected_amounts_by_page", {})[str(page_index)] = matches[:20]

    if not result.extracted_text:
        result.warnings.append(
            "No selectable text was found. Scanned-page OCR is not enabled in this build."
        )
    document.close()
    return result


def analyze_docx(filename: str, data: bytes) -> FileAnalysis:
    result = FileAnalysis(filename=filename, file_type="DOCX")
    try:
        document = Document(BytesIO(data))
    except Exception as exc:
        result.warnings.append(f"The DOCX file could not be opened: {exc}")
        return result

    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    result.extracted_text = "\n".join(paragraphs)
    properties = document.core_properties
    result.metadata = {
        "paragraph_count": len(paragraphs),
        "table_count": len(document.tables),
        "title": properties.title,
        "author": properties.author,
        "last_modified_by": properties.last_modified_by,
        "created": str(properties.created) if properties.created else None,
        "modified": str(properties.modified) if properties.modified else None,
    }
    editor = str(properties.last_modified_by or "")
    if editor and any(name in editor.lower() for name in EDITOR_NAMES):
        result.evidence.append(
            Evidence(
                code="DOCX_EDITOR_METADATA",
                title="DOCX metadata references an editor",
                explanation=(
                    f"The last-modified-by field contains '{editor}'. This is provenance context, "
                    "not proof of fraud or alteration."
                ),
                severity="info",
                confidence="low",
                source="metadata",
                location="Document properties",
            )
        )
    if not result.extracted_text:
        result.warnings.append("No paragraph text was extracted from this DOCX file.")
    return result
