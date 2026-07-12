---
title: Underwriting Profile
document_type: normative
status: NORMATIVE
owner: product-underwriting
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
  - examples/05_bind
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Underwriting Profile

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Product / Underwriting Domain  
Last verified: `2026-07-11` / `working-tree`

## Capability
This profile defines the underwriting-specific field meanings and action set for the v0.5 SDK.

## Trust context
Profile conformance establishes that fields are present in the expected shape. It does not establish that the business assertions are true.

## Prerequisites
Required:
- a conformant receipt artifact

## Minimal path
Use one of the canonical actions:
- `recommendation`
- `quote`
- `referral`
- `decline`
- `override`
- `bind`

## Expected artifact
The underwriting profile expects actor, authority, evidence, control, review, outcome, and consequence fields that reflect delegated-authority decision flow.

## Verify
Validate the receipt against `schemas/underwriting-profile-v0.1.json` and verify the signed artifact.

## Expected verification
Workflow helpers emit receipts that match this action set and pass verification before tampering.

## Failure demonstration
Use an unsupported action, omit required evidence, or serialize financial values in a non-canonical shape and profile conformance must fail.

## What this establishes
- The public meaning of underwriting-native fields and actions.

## What this does not establish
- Coverage for banking, legal, or generalized institutional workflows.
- A fairness or compliance judgment.

## Production considerations
Keep the first public profile narrow and delegated-authority specific. New domains require separate versioned profiles.

## Related specifications
- [Receipt specification](receipt-specification.md)
- [Compatibility policy](compatibility-policy.md)

## Integrity metadata
- Schema source: `schemas/underwriting-profile-v0.1.json`
