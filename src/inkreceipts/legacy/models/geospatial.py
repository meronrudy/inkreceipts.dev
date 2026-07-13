from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_serializer


class GeospatialPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float | int | str | None = None
    longitude: float | int | str | None = None
    label: str | None = None


class GeospatialCalculation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    calculation_id: str | None = None
    kind: str | None = None
    from_point_id: str | None = None
    to_point_id: str | None = None
    center_point_id: str | None = None
    target_point_id: str | None = None
    destination_point_id: str | None = None
    azimuth_deg: float | int | str | None = None
    distance_m: float | int | str | None = None
    initial_azimuth_deg: float | int | str | None = None
    final_azimuth_deg: float | int | str | None = None
    point_ids: list[str] | None = None
    segment_distances_m: list[float | int | str] | None = None
    total_distance_m: float | int | str | None = None
    radius_m: float | int | str | None = None
    within_radius: bool | None = None

    @model_serializer(mode="wrap")
    def serialize(self, handler):
        data = handler(self)
        return {key: value for key, value in data.items() if value is not None}


class GeospatialContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    datum: str = "WGS84"
    points: dict[str, GeospatialPoint | dict[str, Any]] = Field(default_factory=dict)
    calculations: list[GeospatialCalculation | dict[str, Any]] = Field(default_factory=list)
