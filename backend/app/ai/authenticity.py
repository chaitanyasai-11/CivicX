from datetime import datetime, timezone
from math import atan2, cos, radians, sin, sqrt
from typing import Any, Dict, List, Optional

from app.ai.forensics import analyze_screen_recapture
from app.core.image_utils import ValidatedImage, phash_hamming_distance


AI_TOOL_SIGNATURES = {
    "midjourney",
    "dall-e",
    "stable diffusion",
    "comfyui",
    "firefly",
    "imagen",
}
EDITING_TOOL_SIGNATURES = {"photoshop", "lightroom", "gimp", "canva", "bing image"}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_r, lat2_r = radians(lat1), radians(lat2)
    d_lat, d_lon = lat2_r - lat1_r, radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(lat1_r) * cos(lat2_r) * sin(d_lon / 2) ** 2
    return 6371.0 * 2 * atan2(sqrt(a), sqrt(max(0.0, 1 - a)))


def _parse_exif_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            parsed = datetime.strptime(value.strip(), fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _is_close_phash(candidate: object, submitted_phash: str) -> bool:
    if not isinstance(candidate, dict):
        return False
    candidate_phash = candidate.get("phash") or candidate.get("image_phash")
    distance = phash_hamming_distance(submitted_phash, str(candidate_phash or ""))
    return distance is not None and distance <= 5


def _normalize_risk(value: object) -> str:
    normalized = str(value or "").strip().lower()
    return normalized if normalized in {"low", "medium", "high"} else "low"


def evaluate_evidence_authenticity(
    *,
    validated_image: ValidatedImage,
    vision_data: Dict[str, Any],
    submitted_lat: float,
    submitted_lon: float,
    gps_accuracy: float | None,
    capture_source: str = "unknown",
    existing_matches: list[dict] | None = None,
    is_mock_location: bool = False,
) -> Dict[str, Any]:
    """Deterministically score image evidence without rejecting missing EXIF by itself."""
    del gps_accuracy  # Reserved for future accuracy-aware scoring.
    risk_flags: List[str] = []
    score = 100
    source = capture_source.strip().lower() or "unknown"
    screen_heuristics = analyze_screen_recapture(validated_image.content)
    heuristic_warnings = screen_heuristics.get("warnings", [])
    if not isinstance(heuristic_warnings, list):
        heuristic_warnings = []

    if source != "camera":
        score = 0
        risk_flags.append(
            "Only live camera captures are accepted. Manual file uploads are disabled "
            "to prevent manipulated or AI-generated evidence."
        )

    ai_score_raw = vision_data.get("ai_generated_score")
    try:
        ai_score = max(0.0, min(1.0, float(ai_score_raw))) if ai_score_raw is not None else 0.0
    except (TypeError, ValueError):
        ai_score = 0.0
    software = (validated_image.exif_software or "").lower()
    ai_tool = any(signature in software for signature in AI_TOOL_SIGNATURES)
    editing_tool = any(signature in software for signature in EDITING_TOOL_SIGNATURES)

    vision_ai_risk = _normalize_risk(vision_data.get("ai_generated_risk"))
    ai_generated_risk = "low"
    if ai_tool or ai_score >= 0.85 or vision_ai_risk == "high":
        ai_generated_risk = "high"
        score -= 55
        risk_flags.append("AI-generated or synthetic image indicators detected")
    elif editing_tool or ai_score >= 0.45 or vision_ai_risk == "medium":
        ai_generated_risk = "medium"
        score -= 20
        risk_flags.append("Editing or AI-like image indicators detected")
    elif validated_image.has_c2pa_hint:
        risk_flags.append("C2PA manifest marker detected; provenance could not be independently verified")

    screen_detected = vision_data.get("is_screen_recapture") is True
    vision_screen_risk = _normalize_risk(vision_data.get("screen_recapture_risk"))
    screen_cues = vision_data.get("screen_recapture_cues")
    cue_list = [str(c).strip() for c in screen_cues if str(c).strip()] if isinstance(screen_cues, list) else []
    strong_heuristic = (
        screen_heuristics["moire_score"] >= 0.55
        or (
            screen_heuristics["bezel_score"] >= 0.55
            and screen_heuristics["glare_score"] >= 0.45
        )
    )
    medium_heuristic = (
        screen_heuristics["moire_score"] >= 0.35
        or screen_heuristics["bezel_score"] >= 0.45
        or screen_heuristics["glare_score"] >= 0.55
    )
    screen_recapture_risk = "low"
    if screen_detected or vision_screen_risk == "high" or strong_heuristic:
        screen_recapture_risk = "high"
        score -= 55
        risk_flags.append("Photo appears to be a recapture of a screen")
    elif cue_list or vision_screen_risk == "medium" or medium_heuristic:
        screen_recapture_risk = "medium"
        score -= 20
        risk_flags.append("Possible screen recapture cues detected")

    watermark_detected = vision_data.get("watermark_detected") is True
    if watermark_detected:
        score -= 55
        risk_flags.append("Stock-photo watermark detected")

    forensic_reasons = vision_data.get("forensic_reasons")
    if isinstance(forensic_reasons, list):
        for reason in forensic_reasons:
            cleaned = str(reason).strip()
            if cleaned and cleaned not in risk_flags:
                risk_flags.append(cleaned)
    for warning in heuristic_warnings:
        cleaned = str(warning).strip()
        if cleaned and cleaned not in risk_flags:
            risk_flags.append(cleaned)

    location_mismatch_km: Optional[float] = None
    if validated_image.exif_latitude is not None and validated_image.exif_longitude is not None:
        location_mismatch_km = round(
            _haversine_km(
                validated_image.exif_latitude,
                validated_image.exif_longitude,
                submitted_lat,
                submitted_lon,
            ),
            3,
        )
        if location_mismatch_km > 2.0:
            score -= 55
            risk_flags.append(f"EXIF GPS differs from submitted location by {location_mismatch_km:.1f} km")
        elif location_mismatch_km > 0.2:
            score -= 10
            risk_flags.append(f"EXIF GPS differs from submitted location by {location_mismatch_km:.1f} km")

    photo_age_hours: Optional[float] = None
    parsed_datetime = _parse_exif_datetime(validated_image.exif_datetime)
    if parsed_datetime:
        photo_age_hours = round(max(0.0, (datetime.now(timezone.utc) - parsed_datetime).total_seconds() / 3600.0), 2)

    reuse_at_another_location = False
    for match in existing_matches or []:
        if not isinstance(match, dict):
            continue
        same_sha = bool(match.get("sha256") or match.get("image_hash")) and (
            str(match.get("sha256") or match.get("image_hash")) == validated_image.sha256
        )
        close_phash = _is_close_phash(match, validated_image.phash)
        match_lat, match_lon = match.get("latitude"), match.get("longitude")
        if (same_sha or close_phash) and isinstance(match_lat, (int, float)) and isinstance(match_lon, (int, float)):
            distance_m = _haversine_km(float(match_lat), float(match_lon), submitted_lat, submitted_lon) * 1000.0
            if distance_m > 200.0:
                reuse_at_another_location = True
                break
    if reuse_at_another_location:
        score -= 55
        risk_flags.append("Same or very similar evidence was reused at a different location")

    if is_mock_location:
        score -= 100
        risk_flags.append("Mock/spoofed GPS location detected on device")

    if not validated_image.exif_datetime and not validated_image.exif_camera_make and not validated_image.exif_camera_model:
        score -= 5
        risk_flags.append("Camera metadata is missing; a live photo is still accepted")

    score = max(0, min(100, score))
    high_risk = ai_generated_risk == "high" or screen_recapture_risk == "high"
    medium_risk = ai_generated_risk == "medium" or screen_recapture_risk == "medium"
    if (
        score < 45
        or high_risk
        or (location_mismatch_km is not None and location_mismatch_km > 2.0)
        or reuse_at_another_location
        or is_mock_location
        or source != "camera"
        or watermark_detected
    ):
        verdict = "rejected"
    elif score < 75 or medium_risk:
        verdict = "needs_review"
    else:
        verdict = "verified"

    return {
        "ai_generated_risk": ai_generated_risk,
        "screen_recapture_risk": screen_recapture_risk,
        "watermark_detected": watermark_detected,
        "forensic_reasons": [
            str(reason).strip()
            for reason in (vision_data.get("forensic_reasons") or [])
            if str(reason).strip()
        ] if isinstance(vision_data.get("forensic_reasons"), list) else [],
        "screen_heuristics": screen_heuristics,
        "moire_score": screen_heuristics["moire_score"],
        "moiré_score": screen_heuristics["moiré_score"],
        "warnings": heuristic_warnings,
        "location_mismatch_km": location_mismatch_km,
        "photo_age_hours": photo_age_hours,
        "score": score,
        "verdict": verdict,
        "risk_flags": risk_flags,
    }
