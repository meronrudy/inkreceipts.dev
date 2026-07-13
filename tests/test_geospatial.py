from __future__ import annotations

import pytest

from tests.support import load_sdk, load_sdk_submodule

ink = load_sdk()
exit_codes = load_sdk_submodule("exit_codes")


def test_wgs84_geodesic_helpers_cover_inverse_direct_path_and_radius() -> None:
    inverse = ink.geodesic_inverse(
        {"latitude": 51.5074, "longitude": -0.1278},
        {"latitude": 48.8566, "longitude": 2.3522},
    )
    assert inverse.kind == "inverse"
    assert inverse.distance_m == pytest.approx(343923.120091)
    assert inverse.initial_azimuth_deg == pytest.approx(148.045928)
    assert inverse.final_azimuth_deg == pytest.approx(149.951405)

    destination, direct = ink.geodesic_direct(
        {"latitude": 51.5074, "longitude": -0.1278},
        azimuth_deg=120,
        distance_m=1000,
    )
    assert direct.kind == "direct"
    assert direct.distance_m == pytest.approx(1000.0)
    assert destination.latitude == pytest.approx(51.502905)
    assert destination.longitude == pytest.approx(-0.115328)

    path = ink.geodesic_path_length(
        [
            {"latitude": 51.5074, "longitude": -0.1278},
            {"latitude": 51.5007, "longitude": -0.1246},
            {"latitude": 51.5155, "longitude": -0.0922},
        ]
    )
    assert path.kind == "path_length"
    assert path.segment_distances_m == pytest.approx([777.83757, 2787.738173])
    assert path.total_distance_m == pytest.approx(3565.575743)

    radius = ink.geodesic_radius_check(
        {"latitude": 51.5155, "longitude": -0.0922},
        {"latitude": 51.5074, "longitude": -0.1278},
        radius_m=5000,
    )
    assert radius.kind == "radius_check"
    assert radius.distance_m == pytest.approx(2630.641073)
    assert radius.radius_m == pytest.approx(5000.0)
    assert radius.within_radius is True


def test_wgs84_edge_cases_cover_antimeridian_and_near_pole() -> None:
    antimeridian = ink.geodesic_inverse(
        {"latitude": 0, "longitude": 179.9},
        {"latitude": 0, "longitude": -179.9},
    )
    near_pole = ink.geodesic_inverse(
        {"latitude": 89.9, "longitude": 0},
        {"latitude": 89.9, "longitude": 90},
    )

    assert antimeridian.distance_m == pytest.approx(22263.898159)
    assert near_pole.distance_m == pytest.approx(15795.909901)


def test_underwriting_geospatial_builder_produces_named_points_and_calculations() -> None:
    geospatial = ink.underwriting_geospatial(
        insured_location=ink.GeospatialPoint(latitude=51.5074, longitude=-0.1278),
        hazard_location=ink.GeospatialPoint(latitude=51.5007, longitude=-0.1246),
        authority_center=ink.GeospatialPoint(latitude=51.5155, longitude=-0.0922),
        authority_radius_m=5000,
    )

    assert geospatial.datum == "WGS84"
    assert sorted(geospatial.points) == ["authority_center", "hazard_location", "insured_location"]
    assert [item.calculation_id for item in geospatial.calculations] == [
        "insured_to_hazard",
        "insured_to_authority_center",
        "authority_radius_check",
    ]


def test_mock_receipts_carry_geospatial_context() -> None:
    receipt = ink.mock_receipt("quote")
    report = receipt.verify()

    assert report.status == ink.VerificationStatus.PASS
    assert receipt.geospatial is not None


def test_geospatial_validation_reports_shape_failures_without_crashing() -> None:
    receipt_json = ink.mock_receipt("quote").to_json()
    receipt_json["integrity"] = {}
    receipt_json["geospatial"]["points"]["insured_location"]["latitude"] = 91
    report = ink.verify(receipt_json)

    assert report.schema_validity == ink.VerificationStatus.FAIL
    assert any(finding.code == "GEO_INVALID_COORDINATE" for finding in report.findings)
    assert exit_codes.verification_exit_code(report) == int(exit_codes.ExitCode.SCHEMA_INVALID)


def test_geospatial_validation_reports_unknown_point_and_invalid_kind() -> None:
    receipt_json = ink.mock_receipt("quote").to_json()
    receipt_json["integrity"] = {}
    receipt_json["geospatial"]["calculations"][0]["to_point_id"] = "missing-point"
    receipt_json["geospatial"]["calculations"].append({"kind": "rhumb_line"})
    report = ink.verify(receipt_json)

    codes = {finding.code for finding in report.findings}
    assert "GEO_UNKNOWN_POINT_REFERENCE" in codes
    assert "GEO_UNSUPPORTED_CALCULATION_KIND" in codes


def test_geospatial_validation_reports_invalid_path_and_radius_shapes() -> None:
    receipt_json = ink.mock_receipt("quote").to_json()
    receipt_json["integrity"] = {}
    receipt_json["geospatial"]["calculations"] = [
        {
            "kind": "path_length",
            "point_ids": ["insured_location"],
            "segment_distances_m": [],
            "total_distance_m": 0,
        },
        {
            "kind": "radius_check",
            "center_point_id": "insured_location",
            "target_point_id": "hazard_location",
            "radius_m": -5,
            "distance_m": 10,
            "within_radius": "yes",
        },
    ]
    report = ink.verify(receipt_json)

    assert report.schema_validity == ink.VerificationStatus.FAIL
    assert any(finding.code == "GEO_CALCULATION_INVALID" for finding in report.findings)
