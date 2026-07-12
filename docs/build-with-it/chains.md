---
title: Chains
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
  - tests/test_workflows.py
related_examples:
  - examples/06_complete_chain
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Chains

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide links related underwriting receipts through parent receipt identifiers and digests.

## Trust context
Parent references preserve sequence claims. They do not prove that omitted receipts never existed.

## Prerequisites
Required:
- at least one parent receipt

## Minimal path
Create a child receipt with a parent reference from `receipt.as_parent()` or from a workflow helper that accepts parent receipts.

## Expected artifact
Each child receipt records one or more parent entries with `receipt_id` and `sha256`.

## Verify
```bash
inkreceipts verify child.json
```

## Expected verification
Parent references remain stable in the signed payload and fail verification if changed after signing.

## Failure demonstration
Modify a parent digest or reorder a signed parent list. Verification must fail because the signed payload changed.

## What this establishes
- The child receipt commits to the recorded parent values.
- Underwriting chains can be reconstructed from the artifacts.

## What this does not establish
- That every relevant event was captured.
- That parent artifacts are available or externally trusted.

## Production considerations
Use parent chains for sequencing and replay, not as a replacement for workflow state management.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Example source: `examples/06_complete_chain`
- Chain tests: `tests/test_workflows.py`
