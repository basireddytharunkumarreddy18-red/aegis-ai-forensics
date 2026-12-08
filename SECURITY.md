# Security Policy

## Reporting a vulnerability

Do not publish API keys, private documents, identity images, or exploit details in a public issue. Contact the repository maintainer privately through GitHub's security advisory feature when available.

## Handling sensitive evidence

- Keep `.env` and `.streamlit/secrets.toml` out of version control.
- Do not upload real identity documents, insurance claims, or other personal records to public test fixtures.
- AEGIS currently processes uploads in application memory; do not assume the full runtime environment is isolated or suitable for sensitive production evidence.
- DeepSeek receives structured finding metadata for narrative generation, not original file bytes or extracted document text.
- Review all third-party dependencies and model licences before deployment.

## Scope

AEGIS is a research/prototype tool. It is not a certified forensic system, and it must not be used as the sole basis for consequential decisions.
