import uuid
from datetime import datetime

from shapely.geometry import LinearRing, Polygon
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.annotations.constants import AnnotationSource, AnnotationStatus, AnnotationType


class PointSchema(BaseModel):
    x: float = Field(ge=0)
    y: float = Field(ge=0)


def _validate_polygon_geometry(points: list[PointSchema]) -> None:
    coords = [(p.x, p.y) for p in points]
    ring = LinearRing(coords)
    if not ring.is_simple:
        raise ValueError("polygon is self-intersecting")
    poly = Polygon(coords)
    if poly.area == 0:
        raise ValueError("polygon has zero area")


class AnnotationCreate(BaseModel):
    type: AnnotationType
    label: str | None = None
    points: list[PointSchema]
    source: AnnotationSource = AnnotationSource.MANUAL

    @model_validator(mode="after")
    def validate_points(self):
        n = len(self.points)
        if self.type == AnnotationType.RECT:
            if n != 4:
                raise ValueError("rect requires exactly 4 points")
            _validate_polygon_geometry(self.points)
        elif self.type == AnnotationType.POLYGON:
            if n < 3:
                raise ValueError("polygon requires at least 3 points")
            _validate_polygon_geometry(self.points)
        return self


class AnnotationUpdate(BaseModel):
    label: str | None = None
    points: list[PointSchema] | None = None

    @model_validator(mode="after")
    def validate_points(self):
        if self.points is not None:
            if len(self.points) < 3:
                raise ValueError("points must have at least 3 entries")
            _validate_polygon_geometry(self.points)
        return self


class AnnotationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: uuid.UUID
    image_uuid: uuid.UUID
    type: AnnotationType
    label: str | None = None
    points: list[PointSchema]
    ocr_text: str | None = None
    confidence: float | None = None
    source: AnnotationSource
    status: AnnotationStatus
    created_at: datetime
    updated_at: datetime
