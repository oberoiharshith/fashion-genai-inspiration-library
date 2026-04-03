from __future__ import annotations

import json
from typing import Any, Dict

from app.schemas import AIAttributes, ClassificationResult, LocationContext, TimeContext


DEFAULTS = {
    "garment_type": [],
    "style": [],
    "material": [],
    "color_palette": [],
    "pattern": [],
    "season": [],
    "occasion": [],
    "consumer_profile": [],
    "trend_notes": [],
    "designer": "Unknown",
    "location_context": {"continent": "Unknown", "country": "Unknown", "city": "Unknown"},
    "time_context": {"year": None, "month": None, "season": "Unknown"},
}


LIST_FIELDS = [
    "garment_type",
    "style",
    "material",
    "color_palette",
    "pattern",
    "season",
    "occasion",
    "consumer_profile",
    "trend_notes",
]


def _ensure_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if isinstance(value, str):
        parts = [p.strip() for p in value.replace(";", ",").split(",")]
        return [p for p in parts if p]
    return [str(value).strip()]



def normalize_model_output(raw: str | Dict[str, Any]) -> ClassificationResult:
    payload = json.loads(raw) if isinstance(raw, str) else raw
    description = str(payload.get("description", "No description generated.")).strip()
    attributes = {**DEFAULTS, **payload.get("attributes", {})}

    for field in LIST_FIELDS:
        attributes[field] = _ensure_list(attributes.get(field))

    designer = attributes.get("designer") or "Unknown"
    attributes["designer"] = str(designer).strip() or "Unknown"

    location = {**DEFAULTS["location_context"], **(attributes.get("location_context") or {})}
    time_context = {**DEFAULTS["time_context"], **(attributes.get("time_context") or {})}

    attributes["location_context"] = LocationContext(**location)
    attributes["time_context"] = TimeContext(**time_context)

    return ClassificationResult(
        description=description,
        attributes=AIAttributes(**attributes),
    )
