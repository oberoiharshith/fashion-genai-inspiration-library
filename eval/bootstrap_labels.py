from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IMAGES_DIR = ROOT / "test_set" / "images"
LABELS_CSV = ROOT / "test_set" / "labels.csv"

HEADERS = [
    "filename",
    "garment_type",
    "style",
    "material",
    "occasion",
    "location_context",
]


def main() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    image_files = sorted(
        [p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    )
    with LABELS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        for path in image_files:
            writer.writerow([path.name, "", "", "", "", ""])
    print(f"Wrote template for {len(image_files)} images to {LABELS_CSV}")


if __name__ == "__main__":
    main()
