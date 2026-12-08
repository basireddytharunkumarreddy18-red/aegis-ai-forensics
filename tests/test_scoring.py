from aegis.models import Evidence
from aegis.scoring import assess_risk, evidence_contribution


def test_empty_evidence_is_low_with_zero_index():
    assessment = assess_risk([])
    assert assessment.risk_index == 0
    assert assessment.verdict == "LOW"


def test_critical_evidence_triggers_escalation_floor():
    evidence = Evidence(
        code="TEST_CRITICAL",
        title="Critical test finding",
        explanation="Synthetic test evidence.",
        severity="critical",
        confidence="high",
        source="model",
    )
    assessment = assess_risk([evidence])
    assert assessment.risk_index >= 65
    assert assessment.verdict == "HIGH"


def test_evidence_contribution_is_bounded():
    evidence = Evidence("X", "Test", "Test", "critical", "high", "model")
    assert 0 <= evidence_contribution(evidence) <= 1


def test_risk_increases_with_more_independent_findings():
    low = Evidence("A", "A", "A", "low", "low", "ela")
    medium = Evidence("B", "B", "B", "medium", "medium", "document_rule")
    assert assess_risk([low, medium]).risk_index > assess_risk([low]).risk_index
