---
title: Referral Receipts
document_type: guide
status: VERIFIED
owner: underwriting-domain
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_workflows.py
related_examples:
  - examples/03_referral
related_specs:
  - docs/rely-on-it/underwriting-profile.md
  - docs/rely-on-it/receipt-specification.md
---
# Referral Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Underwriting Domain  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page records a referral as a first-class consequential event instead of hiding it in workflow metadata.

## Trust context
The receipt proves the recorded referral step only. It does not prove that a human handled the referral correctly.

## Prerequisites
Required:
- a prior recommendation or equivalent parent receipt reference

## Minimal path
```python
import inkreceipts

receipt = inkreceipts.referral(...)
```

## Expected artifact
The referral receipt records its parent linkage and the downstream referral destination in signed data.

## Verify
```bash
python -m inkreceipts verify artifacts/referral.json
```

## Expected verification
The referral artifact passes verification before mutation and preserves the parent relationship.

## Failure demonstration
Change the recorded parent digest or referral destination and verification fails.

## What this establishes
- A referral can be chained and independently verified.
- Parent references survive as part of the signed payload.

## What this does not establish
- That queue management or human review tooling is included.
- That the referral destination actually took action.

## Production considerations
Use referral receipts as explicit handoff evidence, not as a substitute for workflow state management.

## Related specifications
- [Chains](chains.md)
- [Underwriting profile](../rely-on-it/underwriting-profile.md)

## Integrity metadata
- Example source: `examples/03_referral/main.py`
- Workflow coverage: `tests/test_workflows.py`
