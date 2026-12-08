from aegis.pipeline import analyze_upload


def test_unsupported_extension_is_reported():
    result = analyze_upload("sample.exe", b"not-an-executable")
    assert result.file_type == "unsupported"
    assert result.warnings
