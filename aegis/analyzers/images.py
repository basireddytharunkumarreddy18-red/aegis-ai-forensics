"""Image metadata, Error Level Analysis, and optional model-based classification."""

from __future__ import annotations

from functools import lru_cache
from io import BytesIO
from typing import Any

from PIL import Image, ImageChops, ImageEnhance, ImageOps, ExifTags

from aegis.config import settings
from aegis.models import Evidence, FileAnalysis

FAKE_LABELS = ("fake", "deepfake", "artificial", "ai-generated", "generated", "synthetic")
REAL_LABELS = ("real", "authentic", "original", "human")
EDITOR_NAMES = ("photoshop", "gimp", "canva", "lightroom", "pixlr", "affinity")


@lru_cache(maxsize=2)
def _load_classifier(model_id: str):
    """Load the optional Hugging Face model only when requested."""
    try:
        from transformers import pipeline
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError("Install the optional ML dependencies: pip install -e '.[ml]'.") from exc
    return pipeline("image-classification", model=model_id)


def _fake_probability(predictions: list[dict[str, Any]]) -> float | None:
    fake = 0.0
    real = 0.0
    for prediction in predictions:
        label = str(prediction.get("label", "")).lower().replace("_", "-")
        score = float(prediction.get("score", 0.0))
        if any(token in label for token in FAKE_LABELS):
            fake += score
        elif any(token in label for token in REAL_LABELS):
            real += score
    total = fake + real
    return fake / total if total > 0 else None


def _error_level_analysis(image: Image.Image) -> tuple[Image.Image, float]:
    """Create a visual JPEG recompression difference; this is an inspection aid only."""
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    buffer.seek(0)
    recompressed = Image.open(buffer).convert("RGB")
    diff = ImageChops.difference(image, recompressed)
    extrema = diff.getextrema()
    maximum = max(channel[1] for channel in extrema)
    enhanced = ImageEnhance.Brightness(diff).enhance(255.0 / maximum if maximum else 1.0)
    gray = enhanced.convert("L")
    mean_intensity = sum(gray.getdata()) / max(1, gray.width * gray.height)
    return enhanced, float(mean_intensity)


def _metadata(image: Image.Image) -> dict[str, Any]:
    raw = image.getexif()
    decoded: dict[str, Any] = {}
    for key, value in raw.items():
        name = ExifTags.TAGS.get(key, str(key))
        if isinstance(value, (str, int, float)):
            decoded[name] = value
    return decoded


def analyze_image(filename: str, data: bytes, use_model: bool = False) -> FileAnalysis:
    result = FileAnalysis(filename=filename, file_type="image")
    try:
        image = Image.open(BytesIO(data))
        original_format = image.format or "unknown"
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.load()
    except Exception as exc:
        result.warnings.append(f"The image could not be decoded: {exc}")
        return result

    result.preview = image.copy()
    result.metadata = {
        "format": original_format,
        "width": image.width,
        "height": image.height,
    }
    exif = _metadata(image)
    result.metadata["exif"] = exif

    software = str(exif.get("Software", ""))
    if software and any(editor in software.lower() for editor in EDITOR_NAMES):
        result.evidence.append(
            Evidence(
                code="IMAGE_EDITOR_METADATA",
                title="Editing software recorded in metadata",
                explanation=(
                    f"The image metadata names '{software}'. Editing software metadata alone "
                    "does not establish manipulation; many legitimate workflows rewrite metadata."
                ),
                severity="low",
                confidence="medium",
                source="metadata",
                location="Image EXIF metadata",
            )
        )

    ela_image, ela_intensity = _error_level_analysis(image)
    result.ela_preview = ela_image
    result.metadata["ela_mean_intensity"] = round(ela_intensity, 2)
    if ela_intensity >= 24:
        result.evidence.append(
            Evidence(
                code="ELA_VARIATION",
                title="Elevated recompression variation",
                explanation=(
                    "The recompression-difference view contains elevated variation. ELA is sensitive "
                    "to image quality, format, and editing history and cannot identify a forged region "
                    "on its own. Treat this as a review cue, not proof of tampering."
                ),
                severity="low",
                confidence="low",
                source="ela",
                location="Whole image; inspect the ELA view",
            )
        )

    if use_model:
        try:
            classifier = _load_classifier(settings.image_model_id)
            predictions = classifier(image)
            probability = _fake_probability(predictions)
            result.metadata["image_model_id"] = settings.image_model_id
            result.metadata["image_model_predictions"] = predictions
            if probability is None:
                result.warnings.append(
                    "The image model returned labels that AEGIS cannot safely map to real/fake classes."
                )
            else:
                result.metadata["ai_generated_indicator"] = round(probability, 4)
                if probability >= 0.65:
                    severity, confidence = "high", "medium"
                elif probability >= 0.45:
                    severity, confidence = "medium", "low"
                else:
                    severity, confidence = "info", "low"
                result.evidence.append(
                    Evidence(
                        code="MODEL_AI_IMAGE_INDICATOR",
                        title="AI-image classifier result",
                        explanation=(
                            f"The configured classifier assigned a {probability:.1%} score to its "
                            "fake/AI-labelled classes. Model outputs are dataset-dependent and must "
                            "not be treated as proof or a calibrated probability."
                        ),
                        severity=severity,
                        confidence=confidence,
                        source="model",
                        location="Whole image",
                    )
                )
        except Exception as exc:
            result.warnings.append(f"Optional image model was not run: {exc}")
    else:
        result.warnings.append(
            "Model inference is disabled. Enable it in the interface and install the [ml] extra to run it."
        )

    return result
