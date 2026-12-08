"""File routing and case-level orchestration."""

from __future__ import annotations

from aegis.analyzers.documents import analyze_docx, analyze_pdf
from aegis.analyzers.images import analyze_image
from aegis.models import CaseReport, FileAnalysis
from aegis.scoring import assess_risk

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".pdf", ".docx"}


def analyze_upload(filename: str, data: bytes, use_image_model: bool = False) -> FileAnalysis:
    """Dispatch an in-memory upload to the matching analyzer."""
    if not data:
        return FileAnalysis(filename, "unknown", warnings=["The uploaded file is empty."])
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}:
        return analyze_image(filename, data, use_model=use_image_model)
    if suffix == ".pdf" or data.startswith(b"%PDF-"):
        return analyze_pdf(filename, data)
    if suffix == ".docx":
        return analyze_docx(filename, data)
    return FileAnalysis(
        filename=filename,
        file_type="unsupported",
        warnings=["Unsupported file type. This prototype accepts images, PDF, and DOCX files."],
    )


def analyze_case(uploads: list[tuple[str, bytes]], use_image_model: bool = False) -> CaseReport:
    results = [analyze_upload(name, payload, use_image_model) for name, payload in uploads]
    evidence = [item for result in results for item in result.evidence]
    return CaseReport(files=results, assessment=assess_risk(evidence))
