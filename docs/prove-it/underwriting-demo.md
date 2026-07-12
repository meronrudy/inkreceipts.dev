---
title: Underwriting Demo
document_type: guide
status: VERIFIED
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_cli.py
related_examples:
  - examples/01_recommendation
  - examples/02_straight_through_quote
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# Underwriting Demo

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide shows the underwriting-native fields that become visible in the first receipt: actor, authority, evidence, controls, review, outcome, and consequence.

## Trust context
The demo shows development signing only. The receipt contains an authority claim, not an independently established authority source.

## Prerequisites
Required:
- a working local install

## Minimal path
```bash
inkreceipts demo underwriting --out receipts
cat receipts/underwriting-quote.json
```

## Expected artifact
The quote receipt includes `action=quote`, an MGA actor, a delegated authority profile, evidence references, control statuses, review state, financial outcome, consequence metadata, and signature/trust fields.

## Verify
```bash
inkreceipts verify receipts/underwriting-quote.json
```

## Expected verification
The verification output must report `PASS` for schema, payload integrity, and signature validity while still reporting `SELF_ASSERTED` identity and `NOT_ESTABLISHED` institutional trust.

## Failure demonstration
Mutate any signed underwriting field such as `outcome.premium` or `authority.profile`. Verification must fail and identify the changed path.

## What this establishes
- The underwriting profile is represented in the receipt payload.
- The developer can inspect the consequential fields without reading cryptographic primitives.

## What this does not establish
- That the authority claim was approved by a carrier.
- That the evidence references point to true or complete source data.

## Production considerations
The demo is for developer activation, not an assurance boundary for external reliance.

## Related specifications
- [Underwriting profile](../rely-on-it/underwriting-profile.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Demo output source: `docs/generated/demo-output.txt`
- Example sources: `examples/01_recommendation`, `examples/02_straight_through_quote`
