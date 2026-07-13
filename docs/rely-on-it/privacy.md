---
title: Privacy
document_type: normative
status: NORMATIVE
owner: security-privacy
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_api.py
related_examples:
  - examples/09_redacted_external_receipt
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Privacy

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Security / Privacy  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the privacy posture of the local SDK and the current disclosure mechanism.

## Trust context
Privacy controls reduce disclosed data. They do not prove that every omission is acceptable for every relying party.

## Prerequisites
Required:
- a signed source receipt

## Minimal path
Generate a public receipt through `receipt.disclose(...)`.

## Expected artifact
Sensitive fields can be redacted or replaced while the disclosed artifact is re-signed and linked to the source receipt digest.

## Verify
Verify the disclosed artifact independently and compare its parent digest reference to the source receipt.

## Expected verification
The disclosed artifact passes verification as its own signed payload and disclosure-manifest checks can confirm source/derived digest binding.

## Failure demonstration
If disclosed content is changed after signing, verification fails. If the original receipt is unavailable, the disclosed artifact does not restore omitted detail.

## What this establishes
- The current repo supports deterministic redaction of selected fields.
- External sharing can stay bound to an internal source digest.

## What this does not establish
- Standards-based selective disclosure.
- Encrypted evidence storage.
- Privacy sufficiency for a specific regulatory regime.

## Production considerations
Keep raw evidence detached by default and share only the disclosed derivative necessary for the relying party.

## Related specifications
- [Receipt specification](receipt-specification.md)
- [Reference schema](../reference/schema.md)

## Integrity metadata
- Example source: `examples/09_redacted_external_receipt`
