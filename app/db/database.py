from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parents[2] / "fashion_inspo.db"


SCHEMA = """
CREATE TABLE IF NOT EXISTS images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    image_url TEXT NOT NULL,
    description TEXT NOT NULL,
    attributes_json TEXT NOT NULL,
    annotation_tags TEXT NOT NULL DEFAULT '[]',
    annotation_notes TEXT NOT NULL DEFAULT '',
    annotation_observations TEXT NOT NULL DEFAULT ''
);

CREATE VIRTUAL TABLE IF NOT EXISTS image_search USING fts5(
    description,
    ai_attributes,
    annotations
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn



def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()



def _search_doc(description: str, attributes: dict[str, Any], tags: list[str], notes: str, observations: str) -> tuple[str, str, str]:
    ai_attr_text = json.dumps(attributes, ensure_ascii=False)
    ann_text = " ".join(tags + [notes, observations]).strip()
    return description, ai_attr_text, ann_text



def insert_image(filename: str, image_url: str, description: str, attributes: dict[str, Any]) -> int:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO images (filename, image_url, description, attributes_json) VALUES (?, ?, ?, ?)",
            (filename, image_url, description, json.dumps(attributes)),
        )
        row_id = cur.lastrowid
        desc, ai_attr, ann = _search_doc(description, attributes, [], "", "")
        conn.execute(
            "INSERT INTO image_search (rowid, description, ai_attributes, annotations) VALUES (?, ?, ?, ?)",
            (row_id, desc, ai_attr, ann),
        )
        conn.commit()
        return int(row_id)
    finally:
        conn.close()



def update_annotations(image_id: int, tags: list[str], notes: str, observations: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE images SET annotation_tags = ?, annotation_notes = ?, annotation_observations = ? WHERE id = ?",
            (json.dumps(tags), notes, observations, image_id),
        )
        row = conn.execute("SELECT description, attributes_json FROM images WHERE id = ?", (image_id,)).fetchone()
        desc, ai_attr, ann = _search_doc(row["description"], json.loads(row["attributes_json"]), tags, notes, observations)
        conn.execute("DELETE FROM image_search WHERE rowid = ?", (image_id,))
        conn.execute(
            "INSERT INTO image_search (rowid, description, ai_attributes, annotations) VALUES (?, ?, ?, ?)",
            (image_id, desc, ai_attr, ann),
        )
        conn.commit()
    finally:
        conn.close()



def list_images(filters: dict[str, Any] | None = None, q: str | None = None) -> list[sqlite3.Row]:
    filters = filters or {}
    conn = get_connection()
    try:
        where = []
        args: list[Any] = []
        join_search = False

        if q:
            join_search = True
            where.append("image_search.rowid = images.id AND image_search MATCH ?")
            args.append(q)

        field_map = {
            "garment_type": "$.garment_type",
            "style": "$.style",
            "material": "$.material",
            "color_palette": "$.color_palette",
            "pattern": "$.pattern",
            "occasion": "$.occasion",
            "consumer_profile": "$.consumer_profile",
            "trend_notes": "$.trend_notes",
            "designer": "$.designer",
            "continent": "$.location_context.continent",
            "country": "$.location_context.country",
            "city": "$.location_context.city",
            "year": "$.time_context.year",
            "month": "$.time_context.month",
            "time_season": "$.time_context.season",
        }

        for key, value in filters.items():
            if value in (None, "", [], [""]):
                continue
            if key == "annotation":
                where.append("(annotation_notes LIKE ? OR annotation_observations LIKE ? OR annotation_tags LIKE ?)")
                args.extend([f"%{value}%", f"%{value}%", f"%{value}%"])
                continue
            path = field_map.get(key)
            if not path:
                continue
            if key in {"designer", "year", "month", "continent", "country", "city", "time_season"}:
                where.append(f"json_extract(attributes_json, '{path}') = ?")
                args.append(value)
            else:
                where.append(f"EXISTS (SELECT 1 FROM json_each(images.attributes_json, '{path}') WHERE value = ?)")
                args.append(value)

        sql = "SELECT images.* FROM images"
        if join_search:
            sql += ", image_search"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC"
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()



def get_filter_options() -> dict[str, list[Any]]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT attributes_json FROM images").fetchall()
        data = [json.loads(r[0]) for r in rows]
        options: dict[str, set[Any]] = {
            "garment_type": set(),
            "style": set(),
            "material": set(),
            "color_palette": set(),
            "pattern": set(),
            "occasion": set(),
            "consumer_profile": set(),
            "trend_notes": set(),
            "designer": set(),
            "continent": set(),
            "country": set(),
            "city": set(),
            "year": set(),
            "month": set(),
            "time_season": set(),
        }
        for item in data:
            for key in ["garment_type", "style", "material", "color_palette", "pattern", "occasion", "consumer_profile", "trend_notes"]:
                for value in item.get(key, []):
                    options[key].add(value)
            options["designer"].add(item.get("designer", "Unknown"))
            loc = item.get("location_context", {})
            time_ctx = item.get("time_context", {})
            options["continent"].add(loc.get("continent", "Unknown"))
            options["country"].add(loc.get("country", "Unknown"))
            options["city"].add(loc.get("city", "Unknown"))
            if time_ctx.get("year") is not None:
                options["year"].add(time_ctx.get("year"))
            if time_ctx.get("month") is not None:
                options["month"].add(time_ctx.get("month"))
            options["time_season"].add(time_ctx.get("season", "Unknown"))
        return {k: sorted([v for v in vals if v not in (None, "", [])], key=lambda x: str(x).lower()) for k, vals in options.items()}
    finally:
        conn.close()
