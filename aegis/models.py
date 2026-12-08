"""Typed records shared by the analysis pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class Evidence:
    code: str
    title: str
    explanation: str
    severity: str = "info"  # info, low, medium, high, critical
    confidence: str = "low"  # low, medium, high
    source: str = "rule"
    location: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FileAnalysis:
    filename: str
    file_type: str
    evidence: list[Evidence] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    extracted_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    preview: Any = field(default=None, repr=False)
    ela_preview: Any = field(default=None, repr=False)


@dataclass(slots=True)
class RiskAssessment:
    risk_index: int
    verdict: str
    recommendation: str
    evidence_count: int
    confidence: str
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class CaseReport:
    files: list[FileAnalysis]
    assessment: RiskAssessment

    @property
    def evidence(self) -> list[Evidence]:
        return [item for result in self.files for item in result.evidence]

    def to_dict(self) -> dict[str, Any]:
        return {
            "assessment": self.assessment.to_dict(),
            "files": [
                {
                    "filename": item.filename,
                    "file_type": item.file_type,
                    "evidence": [e.to_dict() for e in item.evidence],
                    "warnings": item.warnings,
                    "metadata": item.metadata,
                    "extracted_text": item.extracted_text,
                }
                for item in self.files
            ],
        }
