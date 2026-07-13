---
title: Signature Specification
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
  - docs/rely-on-it/trust-model.md
  - docs/rely-on-it/verification.md
---
# Signature Specification

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Security  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the signature metadata carried inside a signed receipt.

## Trust context
Signature validity verifies against the supplied key. It does not establish that the key belongs to a trusted institution.

## Prerequisites
Required:
- canonicalized payload bytes
- an Ed25519 signer

## Minimal path
Issue a receipt through the public API and inspect `receipt.integrity.signature`.

## Expected artifact
Signature metadata includes algorithm, key id, organization id when present, environment, purpose, issued and expiry timestamps when present, trust level, public key, and signature value.

## Verify
Run `inkreceipts verify receipt.json`.

## Expected verification
The verifier reports signature validity separately from payload integrity and trust interpretation.

## Failure demonstration
Provide a mismatched key or modify the signed payload. Signature validity must fail.

## What this establishes
- Which key signed the payload.
- Which trust level the signer claimed.

## What this does not establish
- Registry membership.
- Revocation state beyond what the verifier explicitly checked.

## Production considerations
Development keys are valid for local proof only. Production usage requires a signer policy outside the signature object itself.

## Related specifications
- [Trust model](trust-model.md)
- [Verification](verification.md)

## Integrity metadata
- Implementation source: `src/inkreceipts/models/integrity.py`, `src/inkreceipts/crypto/signer.py`
