---
title: Verification
document_type: normative
status: NORMATIVE
owner: security
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_api.py
  - tests/test_cli.py
related_examples:
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/signatures.md
  - docs/rely-on-it/trust-model.md
---
# Verification

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Security  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines how the current verifier reports structural validity, integrity, signature state, trust state, and findings.

## Trust context
Verification MUST report integrity and trust as separate dimensions. A valid signature is not the same thing as institutional trust.

## Prerequisites
Required:
- a receipt artifact or equivalent JSON payload

## Minimal path
Run the public verifier on a receipt path, inline JSON, bytes payload, or `InkReceipt` instance.

## Expected artifact
The verification report includes schema validity, payload integrity, signature validity, authority validity, evidence completeness, signer identity status, institutional trust status, revocation status, trust level, findings, and field changes when present.

## Verify
Compare `docs/generated/verify-pass.txt` and `docs/generated/verify-fail.txt` to the current verifier output.

## Expected verification
Passing receipts report `PASS` for structural validity, payload integrity, and signature validity. Tampered receipts report `FAIL` and identify changed paths.

## Failure demonstration
Malformed-but-parseable partial receipts must now return structured schema failures such as `MISSING_REQUIRED_FIELD`, `MISSING_EVIDENCE`, or `UNSUPPORTED_PROFILE` instead of internal errors.

## What this establishes
- The rules used by the current verifier.
- The separation between cryptographic validity and trust interpretation.

## What this does not establish
- Fairness, compliance, or factual truth.
- External authorization or registry-backed identity.

## Production considerations
Independent verifiers should reproduce the report categories and failure distinctions, not just a boolean result. Consumers should treat malformed-input handling as part of the public verifier contract.

## Related specifications
- [Signatures](signatures.md)
- [Trust model](trust-model.md)

## Integrity metadata
- Implementation sources: `src/inkreceipts/_verification/single.py`, `src/inkreceipts/_verification/chain.py`
- Generated evidence: `docs/generated/verify-pass.txt`, `docs/generated/verify-fail.txt`
