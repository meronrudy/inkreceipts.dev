---
title: Underwriting Patterns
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
  - examples/01_recommendation
  - examples/02_straight_through_quote
  - examples/03_referral
  - examples/04_override
  - examples/05_bind
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# Underwriting Patterns

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide maps the five public workflow helpers to common delegated-authority underwriting events.

## Trust context
These helpers record claims about authority and outcome. They do not independently establish either.

## Prerequisites
Required:
- a signer
- underwriting actor, authority, evidence, controls, review, outcome, and consequence data

## Minimal path
Use:
- `inkreceipts.recommendation(...)`
- `inkreceipts.quote(...)`
- `inkreceipts.referral(...)`
- `inkreceipts.override(...)`
- `inkreceipts.bind(...)`

## Expected artifact
Each helper returns a signed `InkReceipt` with the correct `action` and profile-specific payload.

## Verify
```bash
inkreceipts verify path/to/receipt.json
```

## Expected verification
Each helper produces a receipt that passes schema, payload, and signature checks before tampering.

## Failure demonstration
Use an invalid parent digest or mutate a financial field after issuance. Verification must fail without collapsing trust and integrity into one claim.

## What this establishes
- The helper API surface for canonical underwriting actions.
- Thin workflow-specific constructors over the shared receipt model.

## What this does not establish
- That the helper choice matches the business event without human review.
- That external parties rely on the receipt.

## Production considerations
Keep helper wrappers thin. Application-specific routing and policy logic should stay in the host system.

## Related specifications
- [Underwriting profile](../rely-on-it/underwriting-profile.md)
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Example roots: `examples/01_recommendation` through `examples/05_bind`
- Workflow tests: `tests/test_workflows.py`
