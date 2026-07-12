---
title: Receipt Model
document_type: guide
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_api.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/receipt-specification.md
  - docs/rely-on-it/underwriting-profile.md
---
# Receipt Model

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide explains the public receipt objects a developer passes to `InkReceipt.issue(...)` or the workflow helpers.

## Trust context
Field presence and schema validity do not by themselves establish truth, authority, or institutional trust.

## Prerequisites
Required:
- familiarity with the underwriting quick start

## Minimal path
```python
from inkreceipts import InkReceipt
```

## Expected artifact
An `InkReceipt` contains `action`, `actor`, `authority`, `evidence`, `controls`, `review`, `outcome`, `consequence`, `parents`, and `integrity`.

## Verify
Use the generated schema files:
- `schemas/receipt-v0.1.json`
- `schemas/underwriting-profile-v0.1.json`

## Expected verification
Required fields, enum values, and serialized decimals match the generated schemas.

## Failure demonstration
Omit `evidence` or `controls` and receipt validation must fail before a valid signed receipt is produced.

## What this establishes
- The public receipt shape used by the SDK.
- The difference between outcome and consequence.

## What this does not establish
- Business correctness of the modeled decision.
- External trust in the signer.

## Production considerations
Treat the generated schemas as the external contract and the Python models as one implementation of it.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Underwriting profile](../rely-on-it/underwriting-profile.md)

## Integrity metadata
- Generated schema source: `docs/generated/`
- Schema files: `schemas/receipt-v0.1.json`, `schemas/underwriting-profile-v0.1.json`
