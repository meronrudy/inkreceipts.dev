---
title: Verify a Receipt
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
  - tests/test_cli.py
  - tests/test_api.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/verification.md
  - docs/rely-on-it/trust-model.md
---
# Verify a Receipt

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page verifies one receipt and explains the separate report dimensions without overstating trust.

## Trust context
Signature validity, signer identity, institutional trust, and revocation knowledge are reported separately because the verifier does not prove the same thing for each.

## Prerequisites
Required:
- a receipt JSON artifact

## Minimal path
```bash
python -m inkreceipts verify receipts/underwriting-quote.json
```

## Expected artifact
The verifier reports structural validity, payload integrity, signature validity, authority validity, evidence completeness, signer identity, institutional trust, revocation status, trust level, and any changed fields.

## Verify
```bash
python -m inkreceipts verify receipts/underwriting-quote.json --format json
```

## Expected verification
The JSON output is envelope-wrapped and the text output matches `docs/generated/verify-pass.txt` for the stable demo artifact.

## Failure demonstration
The verifier currently assumes a complete receipt shape in several code paths. Malformed-but-parseable partial receipts can still trigger internal errors instead of clean structured findings.

## What this establishes
- Whether the observed payload matches the signed payload.
- Whether the signature verifies against the supplied key.
- Which trust claims are missing or unestablished.

## What this does not establish
- Legal authority.
- Institutional identity proofing.
- Truthfulness of referenced evidence.

## Production considerations
Use verification as one input into a broader trust decision. Do not collapse `PASS` on signature and payload into a claim of business correctness.

## Related specifications
- [Verification](../rely-on-it/verification.md)
- [Trust model](../rely-on-it/trust-model.md)

## Integrity metadata
- Passing output: `docs/generated/verify-pass.txt`
- Failing output: `docs/generated/verify-fail.txt`
