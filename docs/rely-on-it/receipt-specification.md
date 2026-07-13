---
title: Receipt Specification
document_type: normative
status: NORMATIVE
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# Receipt Specification

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This specification defines the public receipt artifact shape for the v0.5 underwriting SDK.

## Trust context
A receipt records claims and integrity metadata. It does not, by itself, establish institutional identity or legal authority.

## Prerequisites
Required:
- access to the generated schema files
- access to the verification algorithm

## Minimal path
Inspect the current schema in `schemas/receipt-v0.1.json` and validate a generated receipt against it.

## Expected artifact
A receipt MUST include:
- receipt identifier
- schema version
- timestamp
- action
- actor
- authority
- at least one evidence reference
- at least one control result
- review state
- outcome
- consequence
- integrity metadata

A receipt MAY also include:
- one optional top-level `geospatial` block carrying WGS84 points and recorded calculations

## Verify
Validate a generated receipt against `schemas/receipt-v0.1.json` and then verify it with the SDK verifier.

## Expected verification
Schema validation and SDK verification agree on required fields, enum values, and optional geospatial shape rules.

## Failure demonstration
Remove `evidence`, `controls`, or `integrity` fields and validation must fail before the receipt is considered conformant. If `geospatial` is present with out-of-range coordinates or broken point references, structural verification must fail deterministically.

## What this establishes
- The structural contract for the canonical receipt artifact.

## What this does not establish
- Truth of the evidence.
- Completeness of captured events.
- Institutional trust in the signer.

## Production considerations
Independent implementations should treat the schema plus verification and canonicalization specifications as one contract.

## Related specifications
- [Underwriting profile](underwriting-profile.md)
- [Verification](verification.md)
- [Canonicalization](canonicalization.md)

## Integrity metadata
- Schema source: `schemas/receipt-v0.1.json`
- API source: `src/inkreceipts/models/receipt.py`
