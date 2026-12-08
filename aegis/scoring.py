"""Transparent heuristic risk aggregation.

The displayed value is a prioritisation index, NOT a calibrated probability that fraud occurred.
"""

from __future__ import annotations

from collections.abc import Iterable

from aegis.models import Evidence, RiskAssessment

SEVERITY_WEIGHT = {
    "info": 0.05,
    "low": 0.18,
    "medium": 0.42,
    "high": 0.68,
    "critical": 0.92,
}
CONFIDENCE_WEIGHT = {"low": 0.60, "medium": 0.80, "high": 1.00}
SOURCE_RELIABILITY = {
    "model": 0.78,
    "metadata": 0.48,
    "ela": 0.35,
    "document_rule": 0.55,
    "identity": 0.75,
    "llm": 0.15,
    "rule": 0.55,
}


def evidence_contribution(item: Evidence) -> float:
    """Return an explainable contribution in the [0, 1] range."""
    severity = SEVERITY_WEIGHT.get(item.severity.lower(), SEVERITY_WEIGHT["info"])
    confidence = CONFIDENCE_WEIGHT.get(item.confidence.lower(), CONFIDENCE_WEIGHT["low"])
    reliability = SOURCE_RELIABILITY.get(item.source.lower(), SOURCE_RELIABILITY["rule"])
    return min(0.95, severity * confidence * reliability)


def assess_risk(evidence: Iterable[Evidence]) -> RiskAssessment:
    """Combine evidence using a transparent noisy-OR style heuristic."""
    items = list(evidence)
    if not items:
        return RiskAssessment(
            risk_index=0,
            verdict="LOW",
            recommendation="No configured checks raised an alert. Review the input quality and scope.",
            evidence_count=0,
            confidence="Low",
            explanation=(
                "No suspicious indicators were produced. This is not proof that a file is authentic."
            ),
        )

    residual = 1.0
    for item in items:
        residual *= 1.0 - evidence_contribution(item)
    risk_index = round((1.0 - residual) * 100)

    # Strong, corroborated findings should not be averaged away by unrelated clean files.
    if any(item.severity.lower() == "critical" for item in items):
        risk_index = max(risk_index, 65)

    if risk_index >= 65:
        verdict = "HIGH"
        recommendation = "Escalate for qualified manual forensic review before relying on this material."
    elif risk_index >= 30:
        verdict = "REVIEW"
        recommendation = "Inspect the listed evidence and compare it with trusted source material."
    else:
        verdict = "LOW"
        recommendation = "No strong alert was raised; retain normal verification and provenance checks."

    confidence_rank = {"low": 0, "medium": 1, "high": 2}
    weakest = min(
        (item.confidence.lower() for item in items),
        key=lambda value: confidence_rank.get(value, 0),
    )
    confidence = weakest.title()
    explanation = (
        f"The risk index combines {len(items)} evidence item(s), weighted by severity, "
        "declared confidence, and source reliability. It is a heuristic triage aid, not a "
        "statistically calibrated fraud probability."
    )
    return RiskAssessment(
        risk_index=risk_index,
        verdict=verdict,
        recommendation=recommendation,
        evidence_count=len(items),
        confidence=confidence,
        explanation=explanation,
    )
