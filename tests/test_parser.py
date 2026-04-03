from app.services.parser import normalize_model_output


def test_normalize_model_output_parses_lists_and_nested_context():
    raw = {
        "description": "Red embroidered dress in a market setting.",
        "attributes": {
            "garment_type": "dress, top",
            "style": ["bohemian"],
            "material": None,
            "location_context": {"continent": "Asia", "country": "India", "city": "Jaipur"},
            "time_context": {"year": 2025, "month": 3, "season": "spring"},
        },
    }
    result = normalize_model_output(raw)
    assert result.attributes.garment_type == ["dress", "top"]
    assert result.attributes.material == []
    assert result.attributes.location_context.city == "Jaipur"
    assert result.attributes.time_context.year == 2025
