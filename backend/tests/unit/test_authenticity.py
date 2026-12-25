from datetime import datetime, timezone
from io import BytesIO

from PIL import Image

from app.ai.authenticity import evaluate_evidence_authenticity
from app.core.image_utils import ValidatedImage


def _image_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (320, 240), (80, 120, 160)).save(buf, format="JPEG")
    return buf.getvalue()


def _validated(**updates) -> ValidatedImage:
    values = {
        "content": _image_bytes(),
        "mime_type": "image/jpeg",
        "extension": "jpg",
        "sha256": "a" * 64,
        "width": 320,
        "height": 240,
        "phash": "0000000000000000",
        "exif_datetime": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
        "exif_camera_make": "Example",
        "exif_camera_model": "Camera",
    }
    values.update(updates)
    return ValidatedImage(**values)


def _clean_vision() -> dict:
    return {
        "is_screen_recapture": False,
        "screen_recapture_cues": [],
        "ai_generated_score": 0.0,
        "ai_artifacts": [],
    }


def test_clean_live_camera_photo_is_verified():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data=_clean_vision(),
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["verdict"] == "verified"
    assert result["score"] >= 75


def test_ai_software_and_high_gemini_score_is_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(exif_software="Midjourney"),
        vision_data={**_clean_vision(), "ai_generated_score": 0.96},
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["ai_generated_risk"] == "high"
    assert result["verdict"] == "rejected"


def test_screen_recapture_is_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data={
            **_clean_vision(),
            "is_screen_recapture": True,
            "screen_recapture_cues": ["screen bezel", "moire pattern"],
        },
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["screen_recapture_risk"] == "high"
    assert result["verdict"] == "rejected"


def test_exif_gps_mismatch_over_two_km_is_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(exif_latitude=17.385, exif_longitude=78.4867),
        vision_data=_clean_vision(),
        submitted_lat=17.45,
        submitted_lon=78.55,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["location_mismatch_km"] is not None
    assert result["location_mismatch_km"] > 2.0
    assert result["verdict"] == "rejected"


def test_missing_exif_is_not_unfairly_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(
            exif_datetime=None,
            exif_camera_make=None,
            exif_camera_model=None,
        ),
        vision_data=_clean_vision(),
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=None,
        capture_source="camera",
    )
    assert result["verdict"] in {"verified", "needs_review"}
    assert result["verdict"] != "rejected"


def test_same_phash_reused_at_different_location_is_flagged():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data=_clean_vision(),
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
        existing_matches=[
            {
                "sha256": "a" * 64,
                "phash": "0000000000000000",
                "latitude": 18.0,
                "longitude": 79.0,
            }
        ],
    )
    assert result["verdict"] == "rejected"
    assert "reused at a different location" in " ".join(result["risk_flags"])


def test_mock_location_is_automatically_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data=_clean_vision(),
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
        is_mock_location=True,
    )
    assert result["verdict"] == "rejected"
    assert "Mock/spoofed GPS location detected on device" in result["risk_flags"]


def test_non_camera_capture_is_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data=_clean_vision(),
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="gallery",
    )
    assert result["verdict"] == "rejected"
    assert "Only live camera captures are accepted" in " ".join(result["risk_flags"])


def test_high_vision_screen_risk_forces_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data={
            **_clean_vision(),
            "screen_recapture_risk": "high",
            "forensic_reasons": ["Laptop bezel and browser tabs visible"],
        },
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["screen_recapture_risk"] == "high"
    assert result["verdict"] == "rejected"


def test_watermark_detected_forces_rejected():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data={
            **_clean_vision(),
            "watermark_detected": True,
            "forensic_reasons": ["Faint Shutterstock watermark visible"],
        },
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["watermark_detected"] is True
    assert result["verdict"] == "rejected"


def test_medium_screen_risk_cannot_be_verified():
    result = evaluate_evidence_authenticity(
        validated_image=_validated(),
        vision_data={
            **_clean_vision(),
            "screen_recapture_risk": "medium",
        },
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["screen_recapture_risk"] == "medium"
    assert result["verdict"] == "needs_review"


def test_synthetic_striped_grid_triggers_screen_heuristic():
    buf = BytesIO()
    image = Image.new("RGB", (256, 256), "white")
    pixels = image.load()
    for y in range(256):
        for x in range(256):
            if x % 4 < 2:
                pixels[x, y] = (20, 20, 20)
    image.save(buf, format="PNG")

    result = evaluate_evidence_authenticity(
        validated_image=_validated(content=buf.getvalue()),
        vision_data=_clean_vision(),
        submitted_lat=17.385,
        submitted_lon=78.4867,
        gps_accuracy=5.0,
        capture_source="camera",
    )
    assert result["screen_heuristics"]["moire_score"] >= 0.55
    assert "Periodic pixel-grid" in " ".join(result["warnings"])
