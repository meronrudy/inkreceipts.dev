---
title: Geospatial
document_type: reference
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
  - tests/test_generated_artifacts.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Geospatial

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the public geospatial receipt block and helper surface.

## Trust context
Geo values are signed host assertions. Verifiers check WGS84 shape, coordinate ranges, and internal point references only.

## Prerequisites
Required:
- the generated receipt schema
- the public Python API inventory

## Minimal path
- Top-level receipt field: `geospatial`
- Datum: `WGS84`
- Point map: `points.<point_id> -> { latitude, longitude, label? }`
- Calculation kinds: `inverse`, `direct`, `path_length`, `radius_check`
- Python helpers: `build_geospatial`, `geodesic_inverse`, `geodesic_direct`, `geodesic_path_length`, `geodesic_radius_check`, `underwriting_geospatial`

## Expected artifact
The generated receipt schema exposes `geospatial` as an optional top-level object, and the generated Python API inventory exposes the public helper and model names.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The generated receipt schema, Python API inventory, and finding-code registry remain synchronized with the current geo implementation.

## Failure demonstration
If a new geo helper, geo field, or geo finding code lands without regenerating artifacts, the generated references drift.

## What this establishes
- Which geo calculation kinds are public today.
- Which geo helper names are intentionally exported from the Python SDK.

## What this does not establish
- Recomputed numeric verification by independent implementations in `0.5.x`.
- Domain-specific hazard or claims semantics beyond the named underwriting bundle.

## Production considerations
Use this page together with the receipt specification and build guide. The reference alone is not a behavioral contract.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Verification](../rely-on-it/verification.md)

## Integrity metadata
- Generated schema source: `public/generated/receipt-v0.1.json`
- Generated API source: `docs/generated/python-api.json`

