---
title: Schema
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
  - docs/rely-on-it/underwriting-profile.md
---
# Schema

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page points to the generated JSON schemas that define the current receipt and profile contracts.

## Trust context
Schema conformance establishes structure only. It does not establish signature validity or institutional trust.

## Prerequisites
Required:
- access to the generated schema files

## Minimal path
Inspect:
- `schemas/receipt-v0.1.json`
- `schemas/underwriting-profile-v0.1.json`
- `schemas/ai-risk-profile-v0.1.json`

## Expected artifact
The repository contains generated schema files synchronized with the current Python models.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
Schema files remain aligned with the current generation script output.

## Failure demonstration
If a model or enum changes without regenerating the schema files, the drift check fails.

## What this establishes
- The structural contract for receipt and profile validation.

## What this does not establish
- Behavioral protocol semantics by itself.
- That a receipt was signed or trusted.

## Production considerations
Use the generated schemas for validation and interop, but pair them with the normative protocol documents for behavior.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Underwriting profile](../rely-on-it/underwriting-profile.md)

## Integrity metadata
- Schema files: `schemas/receipt-v0.1.json`, `schemas/underwriting-profile-v0.1.json`, `schemas/ai-risk-profile-v0.1.json`
