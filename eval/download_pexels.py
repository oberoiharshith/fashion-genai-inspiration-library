from __future__ import annotations

import csv
import os
from pathlib import Path
from typing import Iterable

import requests

PEXELS_API = "https://api.pexels.com/v1/search"
SEARCH_TERMS = [
    "fashion streetwear",
    "artisan market clothing",
    "embroidered dress",
    "tailored blazer",
    "denim jacket",
    "festival outfit",
    "bohemian skirt",
    "minimalist fashion",
]


def fetch_pexels_images(output_dir: Path, per_term: int = 8) -> None:
    api_key = os.getenv("PEXELS_API_KEY")
    if not api_key:
        raise RuntimeError("PEXELS_API_KEY is required to download evaluation images.")
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir.parent / "pexels_manifest.csv"
    rows = []
    seen = set()

    for term in SEARCH_TERMS:
        resp = requests.get(
            PEXELS_API,
            headers={"Authorization": api_key},
            params={"query": term, "per_page": per_term, "orientation": "portrait"},
            timeout=30,
        )
        resp.raise_for_status()
        for photo in resp.json().get("photos", []):
            photo_id = photo["id"]
            if photo_id in seen:
                continue
            seen.add(photo_id)
            image_url = photo["src"]["large"]
            filename = f"pexels_{photo_id}.jpg"
            img_resp = requests.get(image_url, timeout=30)
            img_resp.raise_for_status()
            (output_dir / filename).write_bytes(img_resp.content)
            rows.append({
                "filename": filename,
                "search_term": term,
                "photographer": photo.get("photographer", "Unknown"),
                "pexels_url": photo.get("url", ""),
            })

    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["filename", "search_term", "photographer", "pexels_url"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    fetch_pexels_images(Path(__file__).resolve().parent / "test_set" / "images")
