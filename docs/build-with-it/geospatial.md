---
title: Geospatial Calculations
document_type: guide
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_geospatial.py
  - tests/test_api.py
  - tests/test_cli.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/receipt-specification.md
  - docs/reference/geospatial.md
---
# Geospatial Calculations

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This guide attaches WGS84 geodesic calculations to receipts through the shared top-level `geospatial` block.

## Trust context
The SDK computes geodesic values locally and signs them as receipt content. Independent verifiers validate shape and references only in `0.5.x`; they do not recompute those values.

## Prerequisites
Required:
- editable install
- latitude and longitude coordinates in WGS84 decimal degrees

## Minimal path
```python
import inkreceipts

geospatial = inkreceipts.underwriting_geospatial(
    insured_location=inkreceipts.GeospatialPoint(latitude=51.5074, longitude=-0.1278),
    hazard_location=inkreceipts.GeospatialPoint(latitude=51.5007, longitude=-0.1246),
    authority_center=inkreceipts.GeospatialPoint(latitude=51.5155, longitude=-0.0922),
    authority_radius_m=5000,
)

receipt = inkreceipts.quote(..., geospatial=geospatial)
```

## Expected artifact
The emitted receipt carries `geospatial.datum`, a named point map, and named calculations such as `insured_to_hazard` and `authority_radius_check`.

## Verify
```bash
python -m pytest -q tests/test_geospatial.py tests/test_api.py tests/test_cli.py
```

## Expected verification
Valid geo receipts pass normally. Invalid coordinates, broken point references, malformed path or radius calculations, and unsupported calculation kinds fail structurally with geo finding codes.

## Failure demonstration
Set `geospatial.points.insured_location.latitude=91` or point a calculation at a missing point id and verification fails with `GEO_INVALID_COORDINATE` or `GEO_UNKNOWN_POINT_REFERENCE`.

## What this establishes
- WGS84 geodesic calculations can travel inside the signed receipt artifact.
- Underwriting helpers can emit a standard geo bundle without changing existing action names.

## What this does not establish
- That a relying party recomputed or independently trusted the recorded distances.
- That the coordinates are safe to disclose publicly by default.

## Production considerations
Treat raw coordinates as sensitive. The disclosure flow redacts `geospatial` unless it is explicitly included.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Geospatial reference](../reference/geospatial.md)

## Integrity metadata
- Helper surface: `src/inkreceipts/geo.py`
- Verification coverage: `tests/test_geospatial.py`

