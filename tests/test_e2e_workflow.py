from app.db.database import insert_image


def test_upload_annotate_and_filter_workflow(client, sample_image_bytes):
    upload_response = client.post(
        "/upload",
        files={"file": ("tokyo_jacket_street.png", sample_image_bytes, "image/png")},
        follow_redirects=False,
    )
    assert upload_response.status_code == 303

    search_response = client.get("/api/images", params={"style": "streetwear"})
    assert search_response.status_code == 200
    payload = search_response.json()
    assert len(payload["items"]) == 1
    image_id = payload["items"][0]["id"]

    ann_response = client.post(
        f"/api/images/{image_id}/annotations",
        data={"tags": "hero piece, rack focus", "notes": "Strong styling.", "observations": "Works for Tokyo capsule."},
    )
    assert ann_response.status_code == 200

    filter_ann = client.get("/api/images", params={"annotation": "Tokyo capsule"})
    assert len(filter_ann.json()["items"]) == 1
