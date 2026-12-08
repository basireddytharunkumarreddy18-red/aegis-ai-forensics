"""Optional DeepSeek narrative summary built from structured findings only."""

from __future__ import annotations

import json

from aegis.config import settings
from aegis.models import CaseReport


def generate_investigative_summary(report: CaseReport) -> str:
    """Ask DeepSeek to explain computed findings without re-analysing raw files."""
    if not settings.deepseek_api_key:
        return "DeepSeek summary is unavailable: configure DEEPSEEK_API_KEY in your local .env file."

    try:
        from openai import OpenAI
    except ImportError:
        return "DeepSeek summary is unavailable: install the base project dependencies first."

    payload = report.to_dict()
    # Send findings and metadata only; do not upload original file bytes or full document text.
    for file_item in payload["files"]:
        file_item.pop("extracted_text", None)

    client = OpenAI(api_key=settings.deepseek_api_key, base_url=settings.deepseek_base_url)
    try:
        response = client.chat.completions.create(
            model=settings.deepseek_model,
            temperature=0.2,
            max_tokens=500,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an assistant that explains a forensic triage report. Use ONLY the "
                        "provided structured findings. Do not invent observations, claim certainty, "
                        "or treat metadata/ELA/model scores as proof. State limitations and recommend "
                        "qualified human review for consequential decisions. Keep the summary concise."
                    ),
                },
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
        )
        content = response.choices[0].message.content
        return content.strip() if content else "DeepSeek returned an empty summary."
    except Exception as exc:  # Never fail the forensic pipeline because summary API is down.
        return f"DeepSeek summary could not be generated: {exc}"
