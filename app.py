from __future__ import annotations

import streamlit as st

from aegis.config import settings
from aegis.pipeline import analyze_case
from aegis.reporting import build_html_report
from aegis.services.deepseek import generate_investigative_summary

st.set_page_config(page_title="AEGIS · Forensic Intelligence", page_icon="🛡️", layout="wide")

st.markdown(
    """
    <style>
    .block-container {max-width: 1320px; padding-top: 2.2rem; padding-bottom: 4rem;}
    .aegis-kicker {color:#42D6E8; font-size:.76rem; font-weight:800; letter-spacing:.20em; text-transform:uppercase;}
    .aegis-title {font-size:3rem; font-weight:850; letter-spacing:-.055em; line-height:1.05; margin:.4rem 0;}
    .aegis-subtitle {color:#9AA9BD; font-size:1.05rem; max-width:780px;}
    .aegis-panel {background:linear-gradient(145deg,rgba(20,32,51,.95),rgba(12,20,34,.95));
      border:1px solid rgba(113,145,184,.22); border-radius:18px; padding:22px 24px;}
    .aegis-muted {color:#9AA9BD;}
    </style>
    <div class="aegis-kicker">Multimodal media & document forensics</div>
    <div class="aegis-title">AEGIS <span style="color:#42D6E8">/</span> Forensic Intelligence</div>
    <p class="aegis-subtitle">Inspect submitted images and documents, surface traceable indicators, and generate an explainable triage report.</p>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## 🛡️ AEGIS")
    st.caption("Prototype · Explainable forensic triage")
    st.divider()
    st.markdown("### Analysis settings")
    use_model = st.toggle("Run AI-image classifier", value=False)
    st.caption(f"Configured model: `{settings.image_model_id}`")
    st.caption(f"Maximum per-file size: {settings.max_file_mb} MB")
    st.divider()
    st.markdown("### External services")
    st.write("DeepSeek summary:", "Connected" if settings.deepseek_api_key else "Not configured")
    st.caption("Original file contents are not sent to DeepSeek; only structured findings are used for the summary.")

st.markdown("### 01 · Create an analysis case")
st.markdown('<div class="aegis-muted">Upload one or more supported files. AEGIS processes files in memory and does not create a persistent upload archive.</div>', unsafe_allow_html=True)
uploads = st.file_uploader(
    "Add evidence files",
    type=["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff", "pdf", "docx"],
    accept_multiple_files=True,
    help="Supported: PNG, JPG, WEBP, BMP, TIFF, PDF, DOCX.",
)

if uploads:
    oversized = [item.name for item in uploads if item.size > settings.max_file_bytes]
    if oversized:
        st.error(f"These files exceed the {settings.max_file_mb} MB limit: {', '.join(oversized)}")
    else:
        st.success(f"{len(uploads)} file(s) ready for inspection.")

run = st.button("Run forensic analysis", type="primary", disabled=not uploads or bool(uploads and any(x.size > settings.max_file_bytes for x in uploads)))

if run and uploads:
    payloads = [(item.name, item.getvalue()) for item in uploads]
    with st.spinner("Inspecting files and assembling evidence..."):
        report = analyze_case(payloads, use_image_model=use_model)
    st.session_state["aegis_report"] = report
    st.session_state.pop("aegis_summary", None)

report = st.session_state.get("aegis_report")
if report:
    assessment = report.assessment
    st.divider()
    st.markdown("### 02 · Case assessment")
    left, mid, right = st.columns([1.1, 1, 1])
    left.metric("Risk index", f"{assessment.risk_index}%", help="Heuristic triage index, not a calibrated fraud probability.")
    mid.metric("Triage verdict", assessment.verdict)
    right.metric("Evidence items", assessment.evidence_count)
    st.info(assessment.recommendation)
    st.caption(assessment.explanation)

    st.markdown("### 03 · File-by-file findings")
    for item in report.files:
        with st.expander(f"{item.filename} · {item.file_type}", expanded=True):
            if item.preview is not None:
                image_col, ela_col = st.columns(2)
                image_col.image(item.preview, caption="Original image", use_container_width=True)
                if item.ela_preview is not None:
                    ela_col.image(item.ela_preview, caption="ELA recompression-difference view", use_container_width=True)
            if item.metadata:
                with st.popover("View extracted metadata"):
                    st.json(item.metadata)
            if item.warnings:
                for warning in item.warnings:
                    st.warning(warning)
            if item.evidence:
                for evidence in item.evidence:
                    severity = evidence.severity.upper()
                    message = f"**{evidence.title}** · {severity} · {evidence.confidence.title()} confidence\n\n{evidence.explanation}"
                    if evidence.severity in {"high", "critical"}:
                        st.error(message)
                    elif evidence.severity in {"medium", "low"}:
                        st.warning(message)
                    else:
                        st.info(message)
                    if evidence.location:
                        st.caption(f"Location: {evidence.location} · Source: {evidence.source}")
            else:
                st.success("No configured checks raised an alert for this file.")
            if item.extracted_text:
                with st.expander("Inspect extracted text"):
                    st.text(item.extracted_text[:12000])

    st.markdown("### 04 · Investigative summary")
    if st.button("Generate DeepSeek summary", disabled=not settings.deepseek_api_key):
        with st.spinner("Generating a narrative from the structured findings..."):
            st.session_state["aegis_summary"] = generate_investigative_summary(report)
    if not settings.deepseek_api_key:
        st.caption("Add DEEPSEEK_API_KEY to .env to enable this optional feature.")
    if st.session_state.get("aegis_summary"):
        st.markdown(st.session_state["aegis_summary"])

    st.markdown("### 05 · Export")
    html_report = build_html_report(report)
    st.download_button(
        "Download case report (HTML)",
        data=html_report,
        file_name="aegis_case_report.html",
        mime="text/html",
        type="primary",
    )

st.divider()
st.caption("AEGIS is an experimental decision-support prototype. Findings can be wrong. Do not use this tool as the sole basis for insurance, employment, legal, identity, or other consequential decisions.")
