# Architecture

AEGIS is organised as a thin Streamlit presentation layer over a modular analysis pipeline.

```text
Browser upload
     |
     v
Streamlit UI (app.py)
     |
     v
File router (aegis/pipeline.py)
     |----------------------|
     v                      v
Image analyzer          Document analyzer
(Pillow, optional       (PyMuPDF, python-docx)
 Hugging Face model)          |
     |                       |
     +-----------+-----------+
                 v
         Evidence records
                 |
                 v
      Heuristic scoring engine
                 |
                 v
       Case assessment/report
                 |
        +--------+---------+
        v                  v
  HTML export        Optional DeepSeek
                     narrative summary
```

## Boundaries

- **Analyzers** produce structured findings and warnings. They do not decide a legal or insurance outcome.
- **Scoring** combines severity, source reliability, and declared confidence using a transparent heuristic. The result is a triage index, not a calibrated probability.
- **DeepSeek** receives structured evidence only. It is used to phrase a narrative, not to inspect or classify original files.
- **UI** keeps uploads in memory for the current Streamlit session and exposes findings, extracted text, metadata, ELA view, and an HTML export.

## Current implementation scope

Implemented: PNG/JPEG/WEBP/BMP/TIFF image intake; PDF and DOCX intake; image EXIF inspection; ELA visualisation; optional Hugging Face image classifier; basic PDF metadata/font/text checks; heuristic risk aggregation; optional DeepSeek summary; HTML report export.

Not implemented: forensic localisation with validated segmentation; scanned-PDF OCR; ArcFace identity matching; ForgeGuard/Defacta integration; persistent case storage; authentication; multi-user access control; production deployment controls.
