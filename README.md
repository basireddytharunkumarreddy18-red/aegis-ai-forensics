# AEGIS — Explainable AI-Assisted Media & Document Forensics

<p align="center">
  <strong>Multimodal evidence triage for images and documents, with traceable findings and human-readable reports.</strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="UI" src="https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-pytest-0A9EDC">
  <img alt="Status" src="https://img.shields.io/badge/status-research%20prototype-orange">
</p>

AEGIS is an experimental forensic-triage application that accepts mixed image and document evidence, runs supported inspection engines, consolidates findings into an explainable risk indicator, and produces a downloadable case report. An optional DeepSeek integration turns structured findings into a concise investigative narrative.

> **Important:** AEGIS is a research prototype, not a certified forensic tool. Its risk index is heuristic—not a calibrated probability—and its findings can be wrong. Do not use it as the sole basis for insurance, legal, employment, identity, or other consequential decisions.

## Product workflow

```text
Upload images + PDFs + DOCX
            |
            v
      File type routing
            |
     +------+------+
     |             |
     v             v
 Image checks   Document checks
 - AI model*    - PDF metadata
 - EXIF         - font diversity
 - ELA view     - text extraction
     |             |
     +------+------+
            v
    Structured evidence
            |
            v
  Explainable risk index
            |
      +-----+------+
      |            |
      v            v
 Findings UI   DeepSeek summary*
      |
      v
 Downloadable HTML report

* Optional integration; requires configuration.
```

## What is implemented

| Area | Current capability |
|---|---|
| Multi-file intake | Upload multiple images, PDFs, and DOCX files in one case |
| Image inspection | Image dimensions, EXIF metadata, JPEG recompression-difference (ELA) view |
| AI-image signal | Optional Hugging Face classifier: `dima806/deepfake_vs_real_image_detection` |
| PDF inspection | Metadata, embedded-font diversity, selectable text, basic repeated-label heuristic |
| DOCX inspection | Paragraph text, table count, and core document properties |
| Evidence reporting | Finding title, severity, confidence, source, explanation, and location |
| Risk triage | Transparent heuristic index and LOW / REVIEW / HIGH routing labels |
| AI narrative | Optional DeepSeek summary generated from structured findings—not original file contents |
| Export | Downloadable HTML case report |

See [Architecture](docs/ARCHITECTURE.md) and [Model Registry](docs/MODELS.md) for scope and implementation details.

## Interface

The Streamlit interface is organised around five steps: case upload, case assessment, per-file findings, investigative summary, and report export. The ELA view is shown beside the original image when available. No screenshots are included because the uploaded build-plan PDF did not contain a verified capture of the current running application.

## Requirements

- macOS, Linux, or Windows with Python 3.11 or later (the application code is cross-platform; the optional ML stack depends on compatible PyTorch wheels).
- Internet access for optional Hugging Face model download and DeepSeek summaries.
- A DeepSeek API key only when narrative summaries are required.

## Quick start

```bash
git clone https://github.com/<your-username>/aegis-ai-forensics.git
cd aegis-ai-forensics
python3.11 -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -e .
cp .env.example .env
streamlit run app.py
```

The app opens locally in your browser, typically at `http://localhost:8501`.

### Enable the image classifier (optional)

The classifier downloads model weights on first use. Install the optional machine-learning dependencies:

```bash
pip install -e '.[ml]'
```

Then enable **Run AI-image classifier** in the sidebar. The model can be disabled when you want to use only the lightweight metadata and ELA inspection path.

### Enable DeepSeek summaries (optional)

Open `.env` and set:

```dotenv
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com
```

Restart Streamlit. The **Generate DeepSeek summary** action becomes available after a case has been analysed. AEGIS sends structured findings and selected metadata to the API; it does not send original file bytes or extracted document text through this summary integration.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DEEPSEEK_API_KEY` | unset | Enables optional DeepSeek summaries |
| `DEEPSEEK_MODEL` | `deepseek-chat` | Model name for the DeepSeek API |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API endpoint |
| `AEGIS_IMAGE_MODEL_ID` | `dima806/deepfake_vs_real_image_detection` | Hugging Face image classifier ID |
| `AEGIS_MAX_FILE_MB` | `20` | Per-file upload size limit |

## Risk index and explainability

Each finding includes a code, title, severity, confidence, source, explanation, and (where available) location. The risk index combines these findings using documented severity weights, confidence weights, and source-reliability multipliers. A noisy-OR style aggregation prevents one clean file from simply averaging away unrelated evidence in another file.

| Triage label | Index range | Intended use |
|---|---:|---|
| LOW | 0–29 | No strong indicator was raised by the configured checks |
| REVIEW | 30–64 | Human inspection is recommended |
| HIGH | 65–100 | Escalate for qualified manual review |

The displayed percentage is a **heuristic risk index**, not a probability that a document is fraudulent or an image is AI-generated. Thresholds are initial engineering defaults and have not been statistically calibrated. See `aegis/scoring.py` for the actual rules.

## Repository structure

```text
aegis-ai-forensics/
├── app.py                       # Streamlit application
├── aegis/
│   ├── analyzers/
│   │   ├── images.py            # EXIF, ELA, optional image model
│   │   └── documents.py         # PDF and DOCX inspection
│   ├── services/
│   │   └── deepseek.py          # Optional narrative integration
│   ├── config.py                # Environment-backed settings
│   ├── models.py                # Typed evidence/report records
│   ├── pipeline.py              # Multi-file routing and orchestration
│   ├── reporting.py             # Escaped HTML report generation
│   └── scoring.py               # Explainable triage aggregation
├── docs/
│   ├── ARCHITECTURE.md
│   └── MODELS.md
├── tests/                       # Unit tests
├── .github/workflows/ci.yml     # Lint and test workflow
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

## Tests and code quality

Install development dependencies and run the checks:

```bash
pip install -e '.[dev]'
ruff check .
pytest
```

GitHub Actions runs Ruff and pytest on Python 3.11 and 3.12 for pushes and pull requests to `main`.

## Known limitations

- ELA is a visual recompression-difference technique. It is sensitive to image format, compression history, and processing; it does not prove image manipulation or reliably locate a forged object.
- The image classifier's output depends on its training data and supported label semantics. Model performance has not been independently benchmarked in this repository.
- PDF font diversity and repeated text labels are weak heuristics and can create false positives in legitimate documents.
- Scanned-PDF OCR, validated region localisation, and embedded-image extraction are not implemented in this build.
- Identity verification with ArcFace/DeepFace, Defacta/ForgeGuard integrations, persistent case storage, authentication, and multi-user access control are not implemented.
- The DeepSeek narrative is an optional explanation layer. It is not a detector and can still make mistakes; compare it against the structured findings.
- Uploaded files are processed in memory by the app, but the overall runtime environment has not been security-hardened for sensitive production workloads.

## Roadmap

- Add scanned-document OCR with page-level spans and precise bounding boxes.
- Evaluate image classifiers on a documented, held-out benchmark and report precision/recall.
- Add validated image-forgery localisation and document-field consistency checks.
- Integrate identity comparison only with an explicit consent and privacy model.
- Add persistent case management, authentication, audit logging, and production deployment controls.
- Add regression fixtures using synthetic or appropriately licensed public datasets.

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Security concerns and sensitive evidence should never be posted in public issues; see [SECURITY.md](SECURITY.md).

## Licence

A licence has not yet been selected. Until the repository owner adds a licence, reuse, modification, and redistribution permissions are not explicitly granted.
