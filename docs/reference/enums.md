---
title: Enums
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
  - tests/test_generated_artifacts.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/trust-model.md
---
# Enums

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the generated inventory of public enum values used by the current SDK.

## Trust context
Enum values describe the current public vocabulary. They do not prove that every value is acceptable in every production policy.

## Prerequisites
Required:
- generated enum artifact access

## Minimal path
Inspect `data/generated/public-enums.json`.

## Expected artifact
The generated enum inventory lists actions, review states, trust levels, finding severities, and related public vocabularies.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The enum inventory stays synchronized with the current public models.

## Failure demonstration
If public enum values change without regenerating the artifact set, downstream consumers can misclassify receipts or findings.

## What this establishes
- Which enum values are public in the current line.
- Which vocabularies are safe to automate against today.

## What this does not establish
- Stability across a future major version.
- Policy meaning for every relying party.

## Production considerations
Treat the generated inventory as the authoritative value list and the narrative docs as semantic context.

## Related specifications
- [Trust model](../rely-on-it/trust-model.md)
- [Finding codes](../rely-on-it/finding-codes.md)

## Integrity metadata
- Generated source: `data/generated/public-enums.json`
