# Model and engine registry

This registry separates engines implemented in the repository from integrations that appeared in the original design exploration but are not wired into this build.

| Engine | Identifier / implementation | Status | Role |
|---|---|---|---|
| Deepfake / AI-image classifier | `dima806/deepfake_vs_real_image_detection` | Optional; run only when enabled | Image-level classifier signal |
| Error Level Analysis | Pillow recompression-difference view | Implemented | Visual inspection aid; not a manipulation detector by itself |
| EXIF parser | Pillow | Implemented | Camera/software/date metadata extraction |
| PDF structure/text parser | PyMuPDF | Implemented | Metadata, embedded fonts, selectable text |
| DOCX parser | python-docx | Implemented | Paragraphs, tables count, core properties |
| DeepSeek | `deepseek-chat` via DeepSeek-compatible API | Optional | Narrative summary from structured findings |
| ArcFace / DeepFace | ArcFace with RetinaFace was explored in the build plan | Not integrated in this build | Future identity-comparison extension |
| Defacta / ForgeGuard | Referenced during architecture exploration | Not integrated in this build | Future image/document forgery research |

## Important evaluation note

No accuracy figure is claimed here. Model performance depends on the model version, training data, media source, transformations, and evaluation protocol. Before relying on any model, read its upstream model card, verify its licence, evaluate it on a representative held-out dataset, and record precision/recall and calibration results.
