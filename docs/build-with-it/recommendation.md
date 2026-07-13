---
title: Recommendation Receipts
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
  - tests/test_workflows.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# Recommendation Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page captures the first underwriting recommendation as a signed receipt.

## Trust context
The receipt records a claimed recommendation and its authority boundary. It does not prove the recommendation was correct.

## Prerequisites
Required:
- actor, authority, evidence, controls, review, outcome, and consequence data

## Minimal path
```python
import inkreceipts

receipt = inkreceipts.recommendation(...)
```

## Expected artifact
The helper emits a signed recommendation receipt with the underwriting recommendation profile.

## Verify
```bash
python -m inkreceipts verify artifacts/recommendation.json
```

## Expected verification
The emitted recommendation passes verification before mutation and remains independently portable.

## Failure demonstration
Change the signed recommendation outcome or supporting fields after issuance and verification fails.

## What this establishes
- A recommendation can be issued in the narrow underwriting-native model.
- The helper stays thin over the shared receipt model.

## What this does not establish
- That a full rules engine or workflow host exists in the SDK.
- That the recommendation was relied on downstream.

## Production considerations
Keep business policy in the host application and use the receipt as the evidence boundary.

## Related specifications
- [Underwriting profile](../rely-on-it/underwriting-profile.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Example source: `examples/01_recommendation/main.py`
- Workflow coverage: `tests/test_workflows.py`
