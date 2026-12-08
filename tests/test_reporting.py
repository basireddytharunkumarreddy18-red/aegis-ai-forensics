from aegis.models import CaseReport, Evidence, FileAnalysis
from aegis.reporting import build_html_report
from aegis.scoring import assess_risk


def test_report_escapes_user_supplied_filename_and_text():
    finding = Evidence("XSS", "<script>", "<img src=x onerror=alert(1)>", "medium", "low", "rule")
    result = FileAnalysis("<unsafe>.pdf", "PDF", evidence=[finding])
    report = CaseReport([result], assess_risk([finding]))
    html = build_html_report(report)
    assert "&lt;unsafe&gt;.pdf" in html
    assert "&lt;script&gt;" in html
    assert "<img src=x" not in html
