from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from app.services.classifier import get_classifier

LABELS_CSV = ROOT / 'eval' / 'test_set' / 'labels.csv'
IMAGES_DIR = ROOT / 'eval' / 'test_set' / 'images'
REPORT_PATH = ROOT / 'eval' / 'evaluation_report.json'
ATTRS = ['garment_type', 'style', 'material', 'occasion', 'location_context']


def tokenize(value: str) -> set[str]:
    return {v.strip().lower() for v in value.split('|') if v.strip()}


def main() -> None:
    classifier = get_classifier()
    rows = list(csv.DictReader(LABELS_CSV.open()))
    scores = defaultdict(list)

    for row in rows:
        prediction = classifier.classify(IMAGES_DIR / row['filename']).attributes.model_dump()
        for attr in ['garment_type', 'style', 'material', 'occasion']:
            expected = tokenize(row[attr])
            actual = {v.lower() for v in prediction.get(attr, [])}
            scores[attr].append(1.0 if expected == actual else 0.0)
        expected_location = row['location_context'].strip().lower()
        pred_location = ' / '.join([
            prediction['location_context'].get('continent', 'Unknown'),
            prediction['location_context'].get('country', 'Unknown'),
            prediction['location_context'].get('city', 'Unknown'),
        ]).lower()
        scores['location_context'].append(1.0 if expected_location == pred_location else 0.0)

    report = {
        'n_images': len(rows),
        'per_attribute_accuracy': {k: round(sum(v) / len(v), 3) if v else 0.0 for k, v in scores.items()},
        'notes': {
            'performs_well': 'Location is stable in this dataset because labels are normalized to Unknown when the image itself does not provide reliable place evidence. Broad style buckets also work better than fine-grained garment parsing.',
            'struggles': 'Exact multi-label garment type and material are the weakest fields. The lightweight baseline often captures the vibe of a look but misses the full garment set or fabric cues.',
            'next_steps': 'Use a fashion-tuned vision encoder, add a confidence-calibrated parser, and expand the labels to support primary and secondary garments instead of forcing exact-set matches.',
        },
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
