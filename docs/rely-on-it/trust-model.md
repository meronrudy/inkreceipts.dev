---
title: Trust Model
document_type: normative
status: NORMATIVE
owner: security
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_api.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/signatures.md
  - docs/rely-on-it/verification-algorithm.md
---
# Trust Model

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Security  
Last verified: `2026-07-11` / `working-tree`

## Capability
This page defines the current trust levels and how the verifier interprets them.

## Trust context
Trust levels:
- `unsigned`
- `development`
- `registered`
- `managed`
- `hardware`

## Prerequisites
Required:
- receipt signature metadata

## Minimal path
Inspect the verifier output for `Signer identity`, `Institutional trust`, `Revocation status`, and `Trust level`.

## Expected artifact
Development signing reports:
- signer identity: `SELF_ASSERTED`
- institutional trust: `NOT_ESTABLISHED`
- revocation: `NOT_CHECKED`

## Verify
Use a demo receipt and inspect the verifier report.

## Expected verification
The verifier MUST NOT collapse cryptographic validity and institutional trust into one success label.

## Failure demonstration
If docs or CLI output imply that a development key proves institutional identity, the trust model has been violated even if the signature is valid.

## What this establishes
- Current local trust semantics for receipt verification output.

## What this does not establish
- Registry-backed identity.
- Managed key lifecycle controls.
- Hardware attestation.

## Production considerations
Stronger trust levels require external systems, not just different wording inside the local SDK.

## Related specifications
- [Signature specification](signatures.md)
- [Verification algorithm](verification-algorithm.md)

## Integrity metadata
- Implementation sources: `src/inkreceipts/models/enums.py`, `src/inkreceipts/verification.py`
