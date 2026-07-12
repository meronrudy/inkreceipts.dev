---
title: Signing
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
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/signatures.md
  - docs/rely-on-it/trust-model.md
---
# Signing

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide shows how the SDK signs receipts with development, file, or environment-backed signers.

## Trust context
The default signer is a development file key. That establishes local signing only and leaves institutional trust unestablished.

## Prerequisites
Required:
- a receipt payload

Development-only:
- a writable `HOME` directory for the development key

## Minimal path
```python
from inkreceipts import InkReceipt

receipt = InkReceipt.issue(...)
```

## Expected artifact
The receipt integrity block includes canonicalization, payload digest, signed payload snapshot, and signature metadata with trust level.

## Verify
```bash
inkreceipts doctor
```

## Expected verification
The doctor output confirms that a development key exists and that a demo receipt can be signed and verified locally.

## Failure demonstration
If the development key is replaced unexpectedly or the signed payload is altered, signature verification fails.

## What this establishes
- Which key signed the payload.
- Which trust level the signer claims.

## What this does not establish
- Organizational identity.
- Key registration or revocation state beyond the receipt metadata.

## Production considerations
Use file keys for development only. Production signers should come from managed or organization-controlled key material.

## Related specifications
- [Signature specification](../rely-on-it/signatures.md)
- [Trust model](../rely-on-it/trust-model.md)

## Integrity metadata
- Generated doctor output: `docs/generated/doctor-output.txt`
- Compatibility note: `bankabil` remains a deprecated shim
