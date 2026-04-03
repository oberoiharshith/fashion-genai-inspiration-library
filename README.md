## Quick start
pip install -r requirements.txt
uvicorn app.main:app --reload

# Fashion Garment Classification & Inspiration Web App

A lightweight full-stack web app that helps fashion designers upload inspiration images, automatically extract garment metadata using AI, search and filter across structured attributes, and add their own annotations.

---

## What this includes

### Image upload + AI classification
- Upload garment or street-fashion images.
- Each image is processed into:
  - a natural-language description
  - structured attributes: garment type, style, material, color palette, pattern, season, occasion, consumer profile, trend notes, and location/time context
- Uses a **free local open-source pipeline**:
  - BLIP for caption generation
  - CLIP for zero-shot attribute classification
- Falls back to a deterministic heuristic baseline if model weights are unavailable

---

### Search + dynamic filtering
- Visual image grid for browsing
- Full-text search over descriptions using SQLite FTS5
- Dynamic filters generated from stored metadata (not hardcoded)
- Supports:
  - garment attributes (type, style, material, color, pattern, occasion)
  - contextual filters (continent, country, city, year, month, season, designer)
- Designer annotations:
  - stored separately from AI output
  - fully searchable

---

### Evaluation
- Includes a user-provided dataset of **51 fashion images**
-The baseline is intentionally lightweight and zero-shot, so errors are mostly driven by taxonomy mismatch, weak fabric cues, and the lack of reliable external context such as location or event metadata.
- Manually reviewed labels stored in:


eval/test_set/labels.csv

- Evaluation script computes per-attribute accuracy:
```bash
python eval/evaluate.py
````

* Outputs:

  ```
  eval/evaluation_report.json
  ```

---

### Testing

* Unit test for parsing model output
* Integration test for filter behavior
* End-to-end test covering upload → classify → filter

Run:

```bash
pytest
```

---

## Stack

* Backend: FastAPI
* Frontend: server-rendered HTML + vanilla JS
* Storage: SQLite + FTS5
* Image storage: local filesystem
* Models: BLIP (captioning) + CLIP (zero-shot classification)

---

## Repository structure

```
/app    application source
/eval   evaluation scripts and labeled dataset
/tests  unit, integration, and e2e tests
README.md
```

---

## Local setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:

```
http://127.0.0.1:8000
```

---

## Optional environment variables

```bash
export CLASSIFIER_PROVIDER=local
export FASHION_CAPTION_MODEL=Salesforce/blip-image-captioning-base
export FASHION_ZEROSHOT_MODEL=openai/clip-vit-base-patch32
```

Notes:

* Default uses only local models (no external APIs)
* Set `CLASSIFIER_PROVIDER=heuristic` to force fallback mode

---

## Architecture notes

### Why FastAPI + server-rendered UI?

Minimizes setup complexity while still delivering a complete full-stack workflow suitable for a one-day build.

### Why SQLite FTS5?

Provides lightweight full-text search without introducing external dependencies like Elasticsearch.

### Why BLIP + CLIP?

* BLIP provides strong image captions out of the box
* CLIP enables flexible zero-shot classification without training
* Together they form a simple, fully local pipeline

---

## Evaluation summary (honest)

* **Stronger performance**

  * garment type
  * high-level style

* **Weaker performance**

  * material
  * occasion
  * location context

These attributes often require fine-grained visual cues or external metadata not available in images alone.

The evaluation is intentionally **not over-optimized**. It reflects realistic performance of a lightweight baseline.

---

## Limitations

* Not fine-tuned on a fashion-specific dataset
* Location inference is mostly unavailable (no EXIF or geo signals)
* Attribute taxonomy is simplified for consistency
* Search is lexical, not semantic
* Images stored locally (not production-ready)

---

## What I would do next

1. Fine-tune on a fashion dataset (e.g. DeepFashion)
2. Add embedding-based semantic search
3. Improve taxonomy normalization
4. Add batch ingestion (ZIP uploads)
5. Move storage to cloud + async processing
6. Add user accounts and collaboration

---

## Submission note

This project is intentionally scoped as a one-day proof of concept.

The core workflow works end-to-end:

* upload → classify → search → filter → annotate

It uses only free local models, includes a labeled evaluation set, and provides an honest baseline rather than an artificially optimized result.

