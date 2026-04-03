from __future__ import annotations

import io
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image

os.environ["CLASSIFIER_PROVIDER"] = "heuristic"

from app.db import database
from app.main import app
from app.services.classifier import get_classifier

get_classifier.cache_clear()


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_PATH", db_path)
    database.init_db()
    get_classifier.cache_clear()
    yield


@pytest.fixture()
def client(tmp_path, monkeypatch):
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(exist_ok=True)
    monkeypatch.setattr("app.main.UPLOAD_DIR", upload_dir)
    app.dependency_overrides = {}
    get_classifier.cache_clear()
    return TestClient(app)


@pytest.fixture()
def sample_image_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color=(220, 40, 40))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()