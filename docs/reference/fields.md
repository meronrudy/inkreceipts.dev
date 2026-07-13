---
title: Fields
document_type: reference
status: VERIFIED
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Fields

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page maps the top-level receipt fields to the generated schema and their current meaning.

## Trust context
Field presence and field names do not prove the business assertions those fields carry.

## Prerequisites
Required:
- the generated receipt schema

## Minimal path
Inspect the top-level properties in `schemas/receipt-v0.1.json`.

## Expected artifact
The reference surface can enumerate top-level fields without requiring readers to inspect Python models directly.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The generated schema and site field table remain synchronized with the current receipt model.

## Failure demonstration
If top-level fields drift without updating generated schema output, the field reference becomes stale.

## What this establishes
- Which top-level fields are public today.
- Which fields are required by the current schema.

## What this does not establish
- Semantic sufficiency for any specific relying party.
- Deeper nested field behavior by itself.

## Production considerations
Read field names with the receipt, underwriting-profile, and verification specifications together.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Schema](schema.md)

## Integrity metadata
- Generated schema source: `schemas/receipt-v0.1.json`
