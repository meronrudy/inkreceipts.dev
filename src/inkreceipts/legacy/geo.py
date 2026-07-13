from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from geographiclib.geodesic import Geodesic  # type: ignore[import-untyped]

from .models import Finding, FindingSeverity, GeospatialCalculation, GeospatialContext, GeospatialPoint

ALLOWED_GEOSPATIAL_KINDS = {"inverse", "direct", "path_length", "radius_check"}


def _geospatial_findings(
    *,
    code: str,
    message: str,
    path: str,
    observed: Any = None,
) -> Finding:
    return Finding(
        severity=FindingSeverity.FAIL,
        code=code,
        message=message,
        path=path,
        observed=observed,
    )


def _coerce_point(point: GeospatialPoint | dict[str, Any]) -> GeospatialPoint:
    return point if isinstance(point, GeospatialPoint) else GeospatialPoint.model_validate(point)


def _coerce_number(value: float | int | str | None, *, field_name: str) -> float:
    if value is None:
        raise ValueError(f"{field_name} is required")
    return float(value)


def _serialize_float(value: float) -> float:
    return round(value, 6)


def geospatial_to_json(value: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None) -> Any:
    if isinstance(value, GeospatialContext):
        return value.model_dump(mode="json")
    return value


def geodesic_inverse(
    start: GeospatialPoint | dict[str, Any],
    end: GeospatialPoint | dict[str, Any],
    *,
    from_point_id: str = "from",
    to_point_id: str = "to",
    calculation_id: str | None = None,
) -> GeospatialCalculation:
    origin = _coerce_point(start)
    target = _coerce_point(end)
    result = Geodesic.WGS84.Inverse(
        _coerce_number(origin.latitude, field_name="start.latitude"),
        _coerce_number(origin.longitude, field_name="start.longitude"),
        _coerce_number(target.latitude, field_name="end.latitude"),
        _coerce_number(target.longitude, field_name="end.longitude"),
    )
    return GeospatialCalculation(
        calculation_id=calculation_id,
        kind="inverse",
        from_point_id=from_point_id,
        to_point_id=to_point_id,
        distance_m=_serialize_float(result["s12"]),
        initial_azimuth_deg=_serialize_float(result["azi1"]),
        final_azimuth_deg=_serialize_float(result["azi2"]),
    )


def geodesic_direct(
    start: GeospatialPoint | dict[str, Any],
    *,
    azimuth_deg: float | int | str,
    distance_m: float | int | str,
    from_point_id: str = "from",
    destination_point_id: str = "destination",
    destination_label: str | None = None,
    calculation_id: str | None = None,
) -> tuple[GeospatialPoint, GeospatialCalculation]:
    origin = _coerce_point(start)
    result = Geodesic.WGS84.Direct(
        _coerce_number(origin.latitude, field_name="start.latitude"),
        _coerce_number(origin.longitude, field_name="start.longitude"),
        float(azimuth_deg),
        float(distance_m),
    )
    destination = GeospatialPoint(
        latitude=_serialize_float(result["lat2"]),
        longitude=_serialize_float(result["lon2"]),
        label=destination_label,
    )
    calculation = GeospatialCalculation(
        calculation_id=calculation_id,
        kind="direct",
        from_point_id=from_point_id,
        destination_point_id=destination_point_id,
        azimuth_deg=_serialize_float(float(azimuth_deg)),
        distance_m=_serialize_float(float(distance_m)),
    )
    return destination, calculation


def geodesic_path_length(
    points: list[GeospatialPoint | dict[str, Any]],
    *,
    point_ids: list[str] | None = None,
    calculation_id: str | None = None,
) -> GeospatialCalculation:
    resolved_points = [_coerce_point(point) for point in points]
    if len(resolved_points) < 2:
        raise ValueError("at least two points are required for a geodesic path")
    segment_distances: list[float | int | str] = []
    total_distance = 0.0
    for left, right in zip(resolved_points, resolved_points[1:], strict=False):
        result = Geodesic.WGS84.Inverse(
            _coerce_number(left.latitude, field_name="point.latitude"),
            _coerce_number(left.longitude, field_name="point.longitude"),
            _coerce_number(right.latitude, field_name="point.latitude"),
            _coerce_number(right.longitude, field_name="point.longitude"),
        )
        segment_distance = _serialize_float(result["s12"])
        segment_distances.append(segment_distance)
        total_distance += segment_distance
    resolved_point_ids = point_ids or [f"point_{index + 1}" for index in range(len(resolved_points))]
    return GeospatialCalculation(
        calculation_id=calculation_id,
        kind="path_length",
        point_ids=resolved_point_ids,
        segment_distances_m=segment_distances,
        total_distance_m=_serialize_float(total_distance),
    )


def geodesic_radius_check(
    center: GeospatialPoint | dict[str, Any],
    target: GeospatialPoint | dict[str, Any],
    *,
    radius_m: float | int | str,
    center_point_id: str = "center",
    target_point_id: str = "target",
    calculation_id: str | None = None,
) -> GeospatialCalculation:
    inverse = geodesic_inverse(
        center,
        target,
        from_point_id=center_point_id,
        to_point_id=target_point_id,
        calculation_id=calculation_id,
    )
    resolved_radius = _serialize_float(float(radius_m))
    return GeospatialCalculation(
        calculation_id=calculation_id,
        kind="radius_check",
        center_point_id=center_point_id,
        target_point_id=target_point_id,
        radius_m=resolved_radius,
        distance_m=inverse.distance_m,
        within_radius=bool(inverse.distance_m is not None and float(inverse.distance_m) <= resolved_radius),
    )


def build_geospatial(
    *,
    points: Mapping[str, GeospatialPoint | dict[str, Any]],
    calculations: Sequence[GeospatialCalculation | dict[str, Any]],
    datum: str = "WGS84",
) -> GeospatialContext:
    return GeospatialContext(datum=datum, points=dict(points), calculations=list(calculations))


def underwriting_geospatial(
    *,
    insured_location: GeospatialPoint | dict[str, Any],
    hazard_location: GeospatialPoint | dict[str, Any],
    authority_center: GeospatialPoint | dict[str, Any] | None = None,
    authority_radius_m: float | int | str | None = None,
) -> GeospatialContext:
    insured = _coerce_point(insured_location)
    hazard = _coerce_point(hazard_location)
    points: dict[str, GeospatialPoint] = {
        "insured_location": insured.model_copy(update={"label": insured.label or "Insured location"}),
        "hazard_location": hazard.model_copy(update={"label": hazard.label or "Hazard location"}),
    }
    calculations: list[GeospatialCalculation] = [
        geodesic_inverse(
            points["insured_location"],
            points["hazard_location"],
            from_point_id="insured_location",
            to_point_id="hazard_location",
            calculation_id="insured_to_hazard",
        )
    ]
    if authority_center is not None:
        authority = _coerce_point(authority_center)
        points["authority_center"] = authority.model_copy(update={"label": authority.label or "Authority center"})
        calculations.append(
            geodesic_inverse(
                points["insured_location"],
                points["authority_center"],
                from_point_id="insured_location",
                to_point_id="authority_center",
                calculation_id="insured_to_authority_center",
            )
        )
        if authority_radius_m is not None:
            calculations.append(
                geodesic_radius_check(
                    points["authority_center"],
                    points["insured_location"],
                    radius_m=authority_radius_m,
                    center_point_id="authority_center",
                    target_point_id="insured_location",
                    calculation_id="authority_radius_check",
                )
            )
    return build_geospatial(points=points, calculations=calculations)


def geospatial_json_schema() -> dict[str, Any]:
    point_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["latitude", "longitude"],
        "properties": {
            "latitude": {"type": "number"},
            "longitude": {"type": "number"},
            "label": {"type": ["string", "null"]},
        },
    }
    calculation_id = {"calculation_id": {"type": ["string", "null"]}}
    return {
        "title": "GeospatialContext",
        "type": "object",
        "additionalProperties": False,
        "required": ["datum", "points", "calculations"],
        "properties": {
            "datum": {"const": "WGS84", "type": "string"},
            "points": {
                "type": "object",
                "additionalProperties": point_schema,
            },
            "calculations": {
                "type": "array",
                "items": {
                    "oneOf": [
                        {
                            "type": "object",
                            "additionalProperties": False,
                            "required": [
                                "kind",
                                "from_point_id",
                                "to_point_id",
                                "distance_m",
                                "initial_azimuth_deg",
                                "final_azimuth_deg",
                            ],
                            "properties": {
                                **calculation_id,
                                "kind": {"const": "inverse", "type": "string"},
                                "from_point_id": {"type": "string"},
                                "to_point_id": {"type": "string"},
                                "distance_m": {"type": "number"},
                                "initial_azimuth_deg": {"type": "number"},
                                "final_azimuth_deg": {"type": "number"},
                            },
                        },
                        {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["kind", "from_point_id", "azimuth_deg", "distance_m", "destination_point_id"],
                            "properties": {
                                **calculation_id,
                                "kind": {"const": "direct", "type": "string"},
                                "from_point_id": {"type": "string"},
                                "azimuth_deg": {"type": "number"},
                                "distance_m": {"type": "number"},
                                "destination_point_id": {"type": "string"},
                            },
                        },
                        {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["kind", "point_ids", "segment_distances_m", "total_distance_m"],
                            "properties": {
                                **calculation_id,
                                "kind": {"const": "path_length", "type": "string"},
                                "point_ids": {"type": "array", "items": {"type": "string"}, "minItems": 2},
                                "segment_distances_m": {"type": "array", "items": {"type": "number"}, "minItems": 1},
                                "total_distance_m": {"type": "number"},
                            },
                        },
                        {
                            "type": "object",
                            "additionalProperties": False,
                            "required": [
                                "kind",
                                "center_point_id",
                                "target_point_id",
                                "radius_m",
                                "distance_m",
                                "within_radius",
                            ],
                            "properties": {
                                **calculation_id,
                                "kind": {"const": "radius_check", "type": "string"},
                                "center_point_id": {"type": "string"},
                                "target_point_id": {"type": "string"},
                                "radius_m": {"type": "number"},
                                "distance_m": {"type": "number"},
                                "within_radius": {"type": "boolean"},
                            },
                        },
                    ]
                },
            },
        },
    }


def _coerce_geo_number(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _point_mapping(
    value: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None,
) -> tuple[dict[str, Any] | None, list[Finding]]:
    payload = geospatial_to_json(value)
    if payload is None:
        return None, []
    if not isinstance(payload, dict):
        return None, [
            _geospatial_findings(
                code="GEO_CALCULATION_INVALID",
                message="Geospatial payload must be an object when present.",
                path="geospatial",
                observed=payload,
            )
        ]
    return payload, []


def validate_geospatial(
    value: GeospatialContext | dict[str, Any] | list[Any] | str | int | float | bool | None,
) -> list[Finding]:
    payload, findings = _point_mapping(value)
    if payload is None:
        return findings

    if payload.get("datum") != "WGS84":
        findings.append(
            _geospatial_findings(
                code="GEO_INVALID_DATUM",
                message="Geospatial datum must be WGS84.",
                path="geospatial.datum",
                observed=payload.get("datum"),
            )
        )

    points = payload.get("points")
    point_names: set[str] = set()
    if not isinstance(points, dict):
        findings.append(
            _geospatial_findings(
                code="GEO_CALCULATION_INVALID",
                message="Geospatial points must be a point-id to coordinate mapping.",
                path="geospatial.points",
                observed=points,
            )
        )
        points = {}
    for point_id, point in points.items():
        point_names.add(point_id)
        point_path = f"geospatial.points.{point_id}"
        if isinstance(point, GeospatialPoint):
            point_data: Any = point.model_dump(mode="json")
        else:
            point_data = point
        if not isinstance(point_data, dict):
            findings.append(
                _geospatial_findings(
                    code="GEO_INVALID_COORDINATE",
                    message="Geospatial points must be objects with latitude and longitude.",
                    path=point_path,
                    observed=point_data,
                )
            )
            continue
        latitude = _coerce_geo_number(point_data.get("latitude"))
        longitude = _coerce_geo_number(point_data.get("longitude"))
        if latitude is None or longitude is None or not (-90.0 <= latitude <= 90.0) or not (-180.0 <= longitude <= 180.0):
            findings.append(
                _geospatial_findings(
                    code="GEO_INVALID_COORDINATE",
                    message="Geospatial point coordinates must be finite WGS84 latitude/longitude values.",
                    path=point_path,
                    observed=point_data,
                )
            )

    calculations = payload.get("calculations")
    if not isinstance(calculations, list):
        findings.append(
            _geospatial_findings(
                code="GEO_CALCULATION_INVALID",
                message="Geospatial calculations must be an array.",
                path="geospatial.calculations",
                observed=calculations,
            )
        )
        return findings

    for index, calculation in enumerate(calculations):
        calculation_path = f"geospatial.calculations[{index}]"
        if isinstance(calculation, GeospatialCalculation):
            calculation_data: Any = calculation.model_dump(mode="json")
        else:
            calculation_data = calculation
        if not isinstance(calculation_data, dict):
            findings.append(
                _geospatial_findings(
                    code="GEO_CALCULATION_INVALID",
                    message="Geospatial calculations must be objects.",
                    path=calculation_path,
                    observed=calculation_data,
                )
            )
            continue
        kind = calculation_data.get("kind")
        if kind not in ALLOWED_GEOSPATIAL_KINDS:
            findings.append(
                _geospatial_findings(
                    code="GEO_UNSUPPORTED_CALCULATION_KIND",
                    message="Geospatial calculation kind is unsupported.",
                    path=f"{calculation_path}.kind",
                    observed=kind,
                )
            )
            continue

        if kind == "inverse":
            for field_name in ["from_point_id", "to_point_id"]:
                point_id = calculation_data.get(field_name)
                if not isinstance(point_id, str) or point_id not in point_names:
                    findings.append(
                        _geospatial_findings(
                            code="GEO_UNKNOWN_POINT_REFERENCE",
                            message="Geospatial calculation references an unknown point id.",
                            path=f"{calculation_path}.{field_name}",
                            observed=point_id,
                        )
                    )
            for field_name in ["distance_m", "initial_azimuth_deg", "final_azimuth_deg"]:
                if _coerce_geo_number(calculation_data.get(field_name)) is None:
                    findings.append(
                        _geospatial_findings(
                            code="GEO_CALCULATION_INVALID",
                            message="Inverse geodesic calculations require numeric distance and azimuth outputs.",
                            path=f"{calculation_path}.{field_name}",
                            observed=calculation_data.get(field_name),
                        )
                    )
        elif kind == "direct":
            for field_name in ["from_point_id", "destination_point_id"]:
                point_id = calculation_data.get(field_name)
                if not isinstance(point_id, str) or point_id not in point_names:
                    findings.append(
                        _geospatial_findings(
                            code="GEO_UNKNOWN_POINT_REFERENCE",
                            message="Geospatial calculation references an unknown point id.",
                            path=f"{calculation_path}.{field_name}",
                            observed=point_id,
                        )
                    )
            azimuth = _coerce_geo_number(calculation_data.get("azimuth_deg"))
            distance = _coerce_geo_number(calculation_data.get("distance_m"))
            if azimuth is None:
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Direct geodesic calculations require a numeric azimuth.",
                        path=f"{calculation_path}.azimuth_deg",
                        observed=calculation_data.get("azimuth_deg"),
                    )
                )
            if distance is None or distance <= 0:
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Direct geodesic calculations require a positive distance.",
                        path=f"{calculation_path}.distance_m",
                        observed=calculation_data.get("distance_m"),
                    )
                )
        elif kind == "path_length":
            point_ids = calculation_data.get("point_ids")
            segment_distances = calculation_data.get("segment_distances_m")
            total_distance = _coerce_geo_number(calculation_data.get("total_distance_m"))
            if not isinstance(point_ids, list) or len(point_ids) < 2 or not all(isinstance(item, str) for item in point_ids):
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Path length calculations require at least two point ids.",
                        path=f"{calculation_path}.point_ids",
                        observed=point_ids,
                    )
                )
            else:
                for point_id in point_ids:
                    if point_id not in point_names:
                        findings.append(
                            _geospatial_findings(
                                code="GEO_UNKNOWN_POINT_REFERENCE",
                                message="Geospatial calculation references an unknown point id.",
                                path=f"{calculation_path}.point_ids",
                                observed=point_id,
                            )
                        )
            if not isinstance(segment_distances, list) or any(
                _coerce_geo_number(item) is None or float(item) <= 0 for item in segment_distances
            ):
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Path length calculations require positive segment distances.",
                        path=f"{calculation_path}.segment_distances_m",
                        observed=segment_distances,
                    )
                )
            elif isinstance(point_ids, list) and len(segment_distances) != len(point_ids) - 1:
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Path length calculations require one segment distance per path segment.",
                        path=f"{calculation_path}.segment_distances_m",
                        observed=segment_distances,
                    )
                )
            if total_distance is None or total_distance <= 0:
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Path length calculations require a positive total distance.",
                        path=f"{calculation_path}.total_distance_m",
                        observed=calculation_data.get("total_distance_m"),
                    )
                )
        elif kind == "radius_check":
            for field_name in ["center_point_id", "target_point_id"]:
                point_id = calculation_data.get(field_name)
                if not isinstance(point_id, str) or point_id not in point_names:
                    findings.append(
                        _geospatial_findings(
                            code="GEO_UNKNOWN_POINT_REFERENCE",
                            message="Geospatial calculation references an unknown point id.",
                            path=f"{calculation_path}.{field_name}",
                            observed=point_id,
                        )
                    )
            for field_name in ["radius_m", "distance_m"]:
                number = _coerce_geo_number(calculation_data.get(field_name))
                if number is None or number <= 0:
                    findings.append(
                        _geospatial_findings(
                            code="GEO_CALCULATION_INVALID",
                            message="Radius checks require positive radius and distance values.",
                            path=f"{calculation_path}.{field_name}",
                            observed=calculation_data.get(field_name),
                        )
                    )
            if not isinstance(calculation_data.get("within_radius"), bool):
                findings.append(
                    _geospatial_findings(
                        code="GEO_CALCULATION_INVALID",
                        message="Radius checks require a boolean within_radius result.",
                        path=f"{calculation_path}.within_radius",
                        observed=calculation_data.get("within_radius"),
                    )
                )
    return findings


__all__ = [
    "ALLOWED_GEOSPATIAL_KINDS",
    "build_geospatial",
    "geospatial_json_schema",
    "geospatial_to_json",
    "geodesic_direct",
    "geodesic_inverse",
    "geodesic_path_length",
    "geodesic_radius_check",
    "validate_geospatial",
    "underwriting_geospatial",
]
