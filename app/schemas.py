from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class LocationContext(BaseModel):
    continent: str = "Unknown"
    country: str = "Unknown"
    city: str = "Unknown"


class TimeContext(BaseModel):
    year: Optional[int] = None
    month: Optional[int] = None
    season: str = "Unknown"


class AIAttributes(BaseModel):
    garment_type: List[str] = Field(default_factory=list)
    style: List[str] = Field(default_factory=list)
    material: List[str] = Field(default_factory=list)
    color_palette: List[str] = Field(default_factory=list)
    pattern: List[str] = Field(default_factory=list)
    season: List[str] = Field(default_factory=list)
    occasion: List[str] = Field(default_factory=list)
    consumer_profile: List[str] = Field(default_factory=list)
    trend_notes: List[str] = Field(default_factory=list)
    designer: str = "Unknown"
    location_context: LocationContext = Field(default_factory=LocationContext)
    time_context: TimeContext = Field(default_factory=TimeContext)


class ClassificationResult(BaseModel):
    description: str
    attributes: AIAttributes


class DesignerAnnotations(BaseModel):
    tags: List[str] = Field(default_factory=list)
    notes: str = ""
    observations: str = ""


class ImageRecord(BaseModel):
    id: int
    filename: str
    image_url: str
    description: str
    attributes: AIAttributes
    annotations: DesignerAnnotations
