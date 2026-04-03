from app.db.database import insert_image, list_images


def test_filtering_by_location_and_time():
    insert_image(
        filename="paris_blazer.jpg",
        image_url="/uploads/paris_blazer.jpg",
        description="Tailored blazer photographed in Paris.",
        attributes={
            "garment_type": ["blazer"],
            "style": ["tailored"],
            "material": ["wool"],
            "color_palette": ["black"],
            "pattern": ["solid"],
            "season": ["fall"],
            "occasion": ["work"],
            "consumer_profile": ["women"],
            "trend_notes": ["clean lines"],
            "designer": "Asha",
            "location_context": {"continent": "Europe", "country": "France", "city": "Paris"},
            "time_context": {"year": 2025, "month": 9, "season": "fall"},
        },
    )
    insert_image(
        filename="tokyo_jacket.jpg",
        image_url="/uploads/tokyo_jacket.jpg",
        description="Streetwear denim jacket in Tokyo.",
        attributes={
            "garment_type": ["jacket"],
            "style": ["streetwear"],
            "material": ["denim"],
            "color_palette": ["blue"],
            "pattern": ["solid"],
            "season": ["spring"],
            "occasion": ["daywear"],
            "consumer_profile": ["general"],
            "trend_notes": ["oversized fit"],
            "designer": "Ken",
            "location_context": {"continent": "Asia", "country": "Japan", "city": "Tokyo"},
            "time_context": {"year": 2026, "month": 3, "season": "spring"},
        },
    )

    rows = list_images(filters={"country": "France", "year": 2025, "time_season": "fall"})
    assert len(rows) == 1
    assert rows[0]["filename"] == "paris_blazer.jpg"
