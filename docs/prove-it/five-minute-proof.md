---
title: Five-Minute Proof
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
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/verification-algorithm.md
  - docs/rely-on-it/trust-model.md
---
# Five-Minute Proof

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide produces a signed underwriting receipt, verifies it, mutates it, and shows visible integrity failure.

## Trust context
Trust context: Local development  
Identity status: Self-asserted  
Institutional trust: Not established  
Revocation checking: Not performed

## Prerequisites
Required:
- editable install from the repository

## Minimal path
```bash
inkreceipts demo underwriting --out receipts
inkreceipts verify receipts/underwriting-quote.json
inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
inkreceipts verify receipts/underwriting-quote-tampered.json
```

## Expected artifact
You receive one signed quote receipt, one supporting chain artifact, one passing verification result, and one failing verification result after mutation.

## Verify
```bash
inkreceipts verify receipts/underwriting-quote.json
```

## Expected verification
See [`docs/generated/verify-pass.txt`](../generated/verify-pass.txt).

## Failure demonstration
See [`docs/generated/verify-fail.txt`](../generated/verify-fail.txt). The failure must identify `outcome.premium` as the changed path.

## What this establishes
- The payload was not modified before tampering.
- The signature verifies against the supplied key before tampering.
- A changed financial field breaks integrity verification.

## What this does not establish
- That the signer belongs to a carrier.
- That the development key should be used in production.
- That the premium was correct.

## Production considerations
The proof uses a local file key. Production integrations should replace that with a signer that matches their trust policy.

## Related specifications
- [Verification algorithm](../rely-on-it/verification-algorithm.md)
- [Trust model](../rely-on-it/trust-model.md)

## Integrity metadata
- Demo source: `examples/00_five_minute_proof/main.py`
- Generated outputs: `docs/generated/demo-output.txt`, `docs/generated/verify-pass.txt`, `docs/generated/verify-fail.txt`
