---
title: Evidence Modeling
document_type: guide
status: VERIFIED
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_api.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/receipt-specification.md
  - docs/rely-on-it/privacy.md
---
# Evidence Modeling

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page models evidence references so the receipt can attest to what was consulted without embedding the underlying evidence.

## Trust context
Evidence references preserve what the signer pointed at. They do not prove that the underlying material was truthful or complete.

## Prerequisites
Required:
- one or more evidence references with stable identifiers and digests

## Minimal path
Use evidence items with `kind`, `reference`, `sha256`, and completeness metadata when known.

## Expected artifact
The receipt carries evidence references as signed fields and verification can warn when completeness is explicitly limited.

## Verify
```bash
python -m inkreceipts verify receipt.json
```

## Expected verification
Complete evidence references pass normal verification. Receipts with incomplete evidence can still verify cryptographically while reporting `EVIDENCE_INCOMPLETE`.

## Failure demonstration
Remove all evidence from a would-be receipt or alter a signed evidence reference after issuance and the current verifier reports schema or integrity failure.

## What this establishes
- Evidence references can be recorded and hashed.
- Evidence completeness remains separate from cryptographic integrity.

## What this does not establish
- That the evidence is truthful.
- That the evidence set is sufficient for every relying party.

## Production considerations
Prefer stable references plus digests over embedded evidence payloads unless your disclosure boundary requires otherwise.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Privacy](../rely-on-it/privacy.md)

## Integrity metadata
- Evidence semantics exercised through `tests/test_api.py`
- Example source: `examples/01_recommendation/main.py`
