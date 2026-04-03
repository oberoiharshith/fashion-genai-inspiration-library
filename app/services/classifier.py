from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image

from app.schemas import ClassificationResult
from app.services.parser import normalize_model_output

FASHION_TAXONOMY: dict[str, list[str]] = {
    "garment_type": [
        "dress",
        "jacket",
        "coat",
        "jeans",
        "skirt",
        "shirt",
        "blazer",
        "hoodie",
        "suit",
        "top",
        "pants",
        "sneakers",
        "trousers",
        "sweater",
        "t-shirt",
        "outerwear",
        "shorts",
        "boots",
        "bag",
        "accessory",
    ],
    "style": [
        "streetwear",
        "casual",
        "formal",
        "bohemian",
        "minimalist",
        "vintage",
        "athleisure",
        "resort",
        "avant-garde",
        "romantic",
        "partywear",
    ],
    "material": [
        "denim",
        "leather",
        "cotton",
        "wool",
        "linen",
        "silk",
        "knit",
        "satin",
        "suede",
        "mesh",
        "jersey",
        "tweed",
    ],
    "pattern": [
        "striped",
        "floral",
        "plaid",
        "embroidered",
        "solid",
        "graphic",
        "checkered",
        "printed",
        "textured",
        "polka dot",
    ],
    "season": ["spring", "summer", "fall", "winter", "all-season"],
    "occasion": [
        "daywear",
        "work",
        "party",
        "vacation",
        "evening",
        "festival",
        "street",
        "formal event",
        "weekend",
    ],
    "consumer_profile": [
        "women",
        "men",
        "unisex",
        "youth",
        "luxury shopper",
        "streetwear buyer",
        "resort traveler",
        "general",
    ],
    "trend_notes": [
        "artisan influence",
        "street styling",
        "layering",
        "oversized silhouette",
        "quiet luxury",
        "utility details",
        "color blocking",
        "retro revival",
        "silhouette-led inspiration",
    ],
}


class HeuristicFashionClassifier:
    def classify(self, image_path: Path) -> ClassificationResult:
        filename = image_path.stem.lower()
        colors = self._dominant_palette(image_path)

        garment_type = self._guess_labels(filename, FASHION_TAXONOMY["garment_type"])
        style = self._guess_labels(filename, FASHION_TAXONOMY["style"])
        material = self._guess_labels(filename, FASHION_TAXONOMY["material"])
        pattern = self._guess_labels(filename, FASHION_TAXONOMY["pattern"])
        occasion = self._guess_labels(
            filename,
            ["party", "work", "vacation", "evening", "street", "festival"],
        )

        if "street" in filename and "streetwear" not in style:
            style.append("streetwear")

        style = style or ["casual"]
        material = material or ["Unknown"]
        pattern = pattern or ["solid"]
        occasion = occasion or ["daywear"]

        trend_notes: list[str] = []
        if "market" in filename or "artisan" in filename:
            trend_notes.append("artisan influence")
        if "street" in filename:
            trend_notes.append("street styling")
        if not trend_notes:
            trend_notes = ["silhouette-led inspiration"]

        payload = {
            "description": (
                f"Fashion inspiration image showing {', '.join(garment_type or ['garments'])} "
                f"with {', '.join(style)} styling. Dominant visible colors include {', '.join(colors)}."
            ),
            "attributes": {
                "garment_type": garment_type or ["Unknown"],
                "style": style,
                "material": material,
                "color_palette": colors,
                "pattern": pattern,
                "season": ["summer" if "summer" in filename else "all-season"],
                "occasion": occasion,
                "consumer_profile": ["women" if "women" in filename or "woman" in filename else "general"],
                "trend_notes": trend_notes,
                "designer": "Unknown",
                "location_context": self._location_guess(filename),
                "time_context": {"year": None, "month": None, "season": "Unknown"},
            },
        }
        return normalize_model_output(payload)

    def _guess_labels(self, filename: str, vocab: list[str]) -> list[str]:
        return [label for label in vocab if label in filename]

    def _location_guess(self, filename: str) -> dict[str, Any]:
        if "paris" in filename:
            return {"continent": "Europe", "country": "France", "city": "Paris"}
        if "milan" in filename:
            return {"continent": "Europe", "country": "Italy", "city": "Milan"}
        if "tokyo" in filename:
            return {"continent": "Asia", "country": "Japan", "city": "Tokyo"}
        if "market" in filename:
            return {"continent": "Unknown", "country": "Unknown", "city": "Market"}
        return {"continent": "Unknown", "country": "Unknown", "city": "Unknown"}

    def _dominant_palette(self, image_path: Path) -> list[str]:
        try:
            img = Image.open(image_path).convert("RGB").resize((64, 64))
            pixels = list(img.getdata())
            avg = tuple(sum(c[i] for c in pixels) / len(pixels) for i in range(3))
            return [self._rgb_to_name(avg)]
        except Exception:
            return ["Unknown"]

    def _rgb_to_name(self, rgb: tuple[float, float, float]) -> str:
        r, g, b = rgb
        if r > 180 and g > 180 and b > 180:
            return "white"
        if r < 70 and g < 70 and b < 70:
            return "black"
        if b > r and b > g:
            return "blue"
        if g > r and g > b:
            return "green"
        if r > g and r > b:
            return "red"
        if r > 160 and g > 120 and b < 100:
            return "tan"
        return "neutral"


class LocalFashionClassifier:
    """
    Free, local-first classifier built from open-source Hugging Face models.

    Pipeline:
    1. BLIP image captioning for a natural-language description
    2. CLIP zero-shot image classification against a constrained fashion taxonomy
    3. Lightweight heuristics for color palette and coarse location/time hints

    If model loading fails, the app falls back to HeuristicFashionClassifier so the
    repo still runs locally with minimal setup.
    """

    def __init__(self) -> None:
        self._captioner = None
        self._clip = None
        self._device = self._choose_device()
        self._load_models()

    def _choose_device(self) -> int | str:
        try:
            import torch

            if torch.cuda.is_available():
                return 0
        except Exception:
            pass
        return "cpu"

    def _load_models(self) -> None:
        from transformers import pipeline

        device = -1 if self._device == "cpu" else 0
        self._captioner = pipeline(
            "image-to-text",
            model=os.getenv("FASHION_CAPTION_MODEL", "Salesforce/blip-image-captioning-base"),
            device=device,
        )
        self._clip = pipeline(
            "zero-shot-image-classification",
            model=os.getenv("FASHION_ZEROSHOT_MODEL", "openai/clip-vit-base-patch32"),
            device=device,
        )

    def classify(self, image_path: Path) -> ClassificationResult:
        image = Image.open(image_path).convert("RGB")
        description = self._generate_caption(image)
        colors = HeuristicFashionClassifier()._dominant_palette(image_path)

        garment_type = self._classify_multi_label(image, "garment_type", threshold=0.18, top_k=3) or ["Unknown"]
        style = self._classify_multi_label(image, "style", threshold=0.18, top_k=3) or ["casual"]
        material = self._classify_multi_label(image, "material", threshold=0.16, top_k=2) or ["Unknown"]
        pattern = self._classify_multi_label(image, "pattern", threshold=0.16, top_k=2) or ["solid"]
        season = self._classify_multi_label(image, "season", threshold=0.18, top_k=2) or ["all-season"]
        occasion = self._classify_multi_label(image, "occasion", threshold=0.18, top_k=2) or ["daywear"]
        consumer_profile = self._classify_multi_label(image, "consumer_profile", threshold=0.18, top_k=2) or ["general"]

        style = self._postprocess_style(garment_type, style, description)
        occasion = self._postprocess_occasion(garment_type, occasion, description)
        trend_notes = self._derive_trend_notes(description, style, pattern)

        payload = {
            "description": description,
            "attributes": {
                "garment_type": garment_type,
                "style": style,
                "material": material,
                "color_palette": colors,
                "pattern": pattern,
                "season": season,
                "occasion": occasion,
                "consumer_profile": consumer_profile,
                "trend_notes": trend_notes,
                "designer": "Unknown",
                "location_context": self._infer_location_context(description, image_path.stem.lower()),
                "time_context": {
                    "year": None,
                    "month": None,
                    "season": season[0] if season else "Unknown",
                },
            },
        }
        return normalize_model_output(payload)

    def _generate_caption(self, image: Image.Image) -> str:
        outputs = self._captioner(image)
        if not outputs:
            return "Fashion inspiration image with garments and styling details."
        text = outputs[0].get("generated_text") or outputs[0].get("text") or "Fashion inspiration image."
        text = text.strip()
        if not text.lower().startswith("fashion"):
            text = f"Fashion inspiration image: {text}"
        return text

    def _classify_multi_label(self, image: Image.Image, field: str, threshold: float, top_k: int) -> list[str]:
        candidates = FASHION_TAXONOMY[field]
        results = self._clip(image, candidate_labels=candidates)
        if not isinstance(results, list):
            results = [results]
        picked = [r["label"] for r in results if float(r.get("score", 0.0)) >= threshold][:top_k]
        if not picked and results:
            picked = [results[0]["label"]]
        return picked

    def _postprocess_style(self, garment_type: list[str], style: list[str], description: str) -> list[str]:
        text = description.lower()
        cleaned = list(dict.fromkeys(style))

        if "dress" in garment_type:
            cleaned = [s for s in cleaned if s not in {"athleisure"}]
            if not any(s in cleaned for s in {"formal", "partywear", "romantic", "avant-garde"}):
                if "evening" in text or "gown" in text or "strapless" in text:
                    cleaned.append("partywear")
                elif "floral" in text or "soft" in text:
                    cleaned.append("romantic")

        return cleaned[:3] or ["casual"]

    def _postprocess_occasion(self, garment_type: list[str], occasion: list[str], description: str) -> list[str]:
        text = description.lower()
        cleaned = list(dict.fromkeys(occasion))

        if "dress" in garment_type and "work" in cleaned:
            cleaned = [o for o in cleaned if o != "work"]

        if "dress" in garment_type and not any(o in cleaned for o in {"party", "evening", "formal event"}):
            if "evening" in text or "gown" in text or "strapless" in text:
                cleaned.append("party")

        return cleaned[:2] or ["daywear"]

    def _derive_trend_notes(self, description: str, style: list[str], pattern: list[str]) -> list[str]:
        text = description.lower()
        notes: list[str] = []

        if "market" in text or "artisan" in text or "embroider" in text:
            notes.append("artisan influence")
        if "street" in text or "streetwear" in style:
            notes.append("street styling")
        if "oversized" in text:
            notes.append("oversized silhouette")
        if "layer" in text:
            notes.append("layering")
        if "minimalist" in style:
            notes.append("quiet luxury")
        if "graphic" in pattern or "printed" in pattern:
            notes.append("retro revival")

        return notes or ["silhouette-led inspiration"]

    def _infer_location_context(self, description: str, filename: str) -> dict[str, Any]:
        text = f"{description.lower()} {filename}"
        mappings = {
            "paris": {"continent": "Europe", "country": "France", "city": "Paris"},
            "milan": {"continent": "Europe", "country": "Italy", "city": "Milan"},
            "tokyo": {"continent": "Asia", "country": "Japan", "city": "Tokyo"},
            "london": {"continent": "Europe", "country": "United Kingdom", "city": "London"},
            "new york": {"continent": "North America", "country": "United States", "city": "New York"},
            "market": {"continent": "Unknown", "country": "Unknown", "city": "Market"},
        }
        for key, value in mappings.items():
            if key in text:
                return value
        return {"continent": "Unknown", "country": "Unknown", "city": "Unknown"}


@lru_cache(maxsize=1)
def get_classifier():
    provider = os.getenv("CLASSIFIER_PROVIDER", "local").lower()
    if provider == "heuristic":
        return HeuristicFashionClassifier()
    if provider == "local":
        try:
            return LocalFashionClassifier()
        except Exception:
            return HeuristicFashionClassifier()
    return HeuristicFashionClassifier()