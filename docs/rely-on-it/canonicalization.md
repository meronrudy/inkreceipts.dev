---
title: Canonicalization
document_type: normative
status: NORMATIVE
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/signatures.md
  - docs/rely-on-it/verification.md
---
# Canonicalization

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the byte representation used to compute payload digests and signatures.

## Trust context
Canonicalization supports reproducible signing and verification. It does not by itself establish trust in the signer.

## Prerequisites
Required:
- receipt payload

## Minimal path
Canonicalize the signable payload and hash the canonical bytes before signing.

## Expected artifact
All receipt fields except verification-time commentary are part of the signable payload snapshot recorded in integrity metadata.

## Verify
Compare canonicalized digests across generated receipts and tampered variants.

## Expected verification
Tampering changes the payload digest and therefore invalidates verification.

## Failure demonstration
Reorder, insert, or change any signed material. The canonical digest must change and verification must fail.

## What this establishes
- Deterministic payload bytes for signing and verification within the current implementation.

## What this does not establish
- Cross-language conformance beyond published vectors and implementations.
- Any stronger trust claim than integrity preservation.

## Production considerations
Treat canonicalization as a protocol boundary. Future changes require updated vectors and compatibility review.

## Related specifications
- [Signatures](signatures.md)
- [Verification](verification.md)

## Integrity metadata
- Implementation source: `src/inkreceipts/crypto/canonical.py`
