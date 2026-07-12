---
title: Verification Algorithm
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
  - tests/test_cli.py
related_examples:
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/signatures.md
  - docs/rely-on-it/trust-model.md
---
# Verification Algorithm

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Security  
Last verified: `2026-07-11` / `working-tree`

## Capability
This page defines how the SDK determines schema validity, payload integrity, signature validity, and trust-report fields.

## Trust context
Verification MUST report integrity and trust as separate dimensions.

## Prerequisites
Required:
- a receipt artifact

## Minimal path
Run the public verifier on a receipt path, string, bytes payload, or `InkReceipt` instance.

## Expected artifact
The verification report includes:
- schema validity
- payload integrity
- signature validity
- signer key id
- signer identity status
- institutional trust status
- revocation status
- trust level
- findings
- field changes when present

## Verify
Compare `docs/generated/verify-pass.txt` and `docs/generated/verify-fail.txt` to the current verifier output.

## Expected verification
Passing receipts report `PASS` for schema, payload, and signature. Tampered receipts report `FAIL` and identify changed paths.

## Failure demonstration
At minimum, the verifier MUST distinguish:
- missing or invalid signature metadata
- changed signed payload
- legacy compatibility mode
- missing evidence
- missing controls

## What this establishes
- The rules used by the current verifier.
- The separation between cryptographic validity and trust interpretation.

## What this does not establish
- Fairness, compliance, or factual truth.
- External authorization.

## Production considerations
Independent verifiers should reproduce the report categories and failure distinctions, not merely a boolean result.

## Related specifications
- [Signature specification](signatures.md)
- [Trust model](trust-model.md)

## Integrity metadata
- Implementation source: `src/inkreceipts/verification.py`
- Generated evidence: `docs/generated/verify-pass.txt`, `docs/generated/verify-fail.txt`
