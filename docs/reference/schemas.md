---
title: Schemas Reference
document_type: reference
status: VERIFIED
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
  - docs/rely-on-it/receipt-specification.md
  - docs/rely-on-it/underwriting-profile.md
---
# Schemas Reference

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-11` / `working-tree`

## Capability
This page points readers to the generated JSON schemas that define the current receipt and underwriting profile contracts.

## Trust context
Schema conformance establishes structure only. It does not establish signature validity or external trust.

## Prerequisites
Required:
- access to the generated schema files

## Minimal path
Inspect:
- `schemas/receipt-v0.1.json`
- `schemas/underwriting-profile-v0.1.json`

## Expected artifact
The repository contains generated schema files synchronized with the current Python models.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
Schema files remain byte-for-byte aligned with the current generation script output.

## Failure demonstration
If a model or enum changes without regenerating the schema files, the drift check fails.

## What this establishes
- The structural contract for receipt and underwriting profile validation.

## What this does not establish
- That an implementation follows the protocol semantics correctly.
- That a receipt was signed or trusted.

## Production considerations
Use the generated schemas for validation and interop, but pair them with the normative protocol documents for behavior.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Underwriting profile](../rely-on-it/underwriting-profile.md)

## Integrity metadata
- Schema files: `schemas/receipt-v0.1.json`, `schemas/underwriting-profile-v0.1.json`
