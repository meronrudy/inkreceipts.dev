---
title: Verification
document_type: guide
status: VERIFIED
owner: sdk-core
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
  - docs/rely-on-it/verification-algorithm.md
  - docs/rely-on-it/trust-model.md
---
# Verification

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide explains what the verifier checks and how to interpret its outputs without overstating trust.

## Trust context
Signature validity and payload integrity are distinct from organizational trust. The verifier reports them separately.

## Prerequisites
Required:
- a receipt JSON artifact

## Minimal path
```bash
inkreceipts verify receipt.json
```

## Expected artifact
The verifier returns schema validity, payload integrity, signature validity, signer key id, signer identity status, institutional trust status, revocation status, trust level, and field-level changes when relevant.

## Verify
```python
import inkreceipts
report = inkreceipts.verify("receipt.json")
```

## Expected verification
Passing output is captured in `docs/generated/verify-pass.txt`. Failing output is captured in `docs/generated/verify-fail.txt`.

## Failure demonstration
Verify a tampered receipt. The report must distinguish signed versus observed values and must not collapse everything into a generic “bad receipt” result.

## What this establishes
- Whether the observed payload matches the signed payload.
- Whether the signature verifies against the supplied key.
- Whether the receipt conforms to the current schema.

## What this does not establish
- Legal authority.
- Institutional identity.
- Truth of the evidence references.

## Production considerations
Treat verification output as one component in a broader trust decision. External trust sources remain separate.

## Related specifications
- [Verification algorithm](../rely-on-it/verification-algorithm.md)
- [Trust model](../rely-on-it/trust-model.md)

## Integrity metadata
- Generated outputs: `docs/generated/verify-pass.txt`, `docs/generated/verify-fail.txt`
