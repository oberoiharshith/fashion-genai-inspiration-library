from __future__ import annotations

import json
import shutil
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db.database import get_filter_options, init_db, insert_image, list_images, update_annotations
from app.services.classifier import get_classifier

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Fashion Garment Classification & Inspiration App")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
classifier = get_classifier()


@app.on_event("startup")
def startup() -> None:
    init_db()



def serialize_row(row) -> dict:
    attrs = json.loads(row["attributes_json"])
    return {
        "id": row["id"],
        "filename": row["filename"],
        "image_url": row["image_url"],
        "description": row["description"],
        "attributes": attrs,
        "annotations": {
            "tags": json.loads(row["annotation_tags"]),
            "notes": row["annotation_notes"],
            "observations": row["annotation_observations"],
        },
    }


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    rows = [serialize_row(r) for r in list_images()]
    filters = get_filter_options()
    return templates.TemplateResponse("index.html", {"request": request, "images": rows, "filters": filters})


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    target = UPLOAD_DIR / file.filename
    with target.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    result = classifier.classify(target)
    image_id = insert_image(
        filename=file.filename,
        image_url=f"/uploads/{file.filename}",
        description=result.description,
        attributes=result.attributes.model_dump(),
    )
    return RedirectResponse(url=f"/?uploaded={image_id}", status_code=303)


@app.get("/api/images")
def get_images(
    q: str | None = None,
    garment_type: str | None = None,
    style: str | None = None,
    material: str | None = None,
    color_palette: str | None = None,
    pattern: str | None = None,
    occasion: str | None = None,
    consumer_profile: str | None = None,
    trend_notes: str | None = None,
    continent: str | None = None,
    country: str | None = None,
    city: str | None = None,
    year: int | None = None,
    month: int | None = None,
    time_season: str | None = None,
    designer: str | None = None,
    annotation: str | None = None,
):
    filters = {
        "garment_type": garment_type,
        "style": style,
        "material": material,
        "color_palette": color_palette,
        "pattern": pattern,
        "occasion": occasion,
        "consumer_profile": consumer_profile,
        "trend_notes": trend_notes,
        "continent": continent,
        "country": country,
        "city": city,
        "year": year,
        "month": month,
        "time_season": time_season,
        "designer": designer,
        "annotation": annotation,
    }
    rows = [serialize_row(r) for r in list_images(filters=filters, q=q)]
    return JSONResponse({"items": rows, "filters": get_filter_options()})


@app.post("/api/images/{image_id}/annotations")
def save_annotations(
    image_id: int,
    tags: str = Form(""),
    notes: str = Form(""),
    observations: str = Form(""),
):
    parsed_tags = [t.strip() for t in tags.split(",") if t.strip()]
    update_annotations(image_id, parsed_tags, notes, observations)
    return JSONResponse({"ok": True})
