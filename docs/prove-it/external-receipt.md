---
title: Restricted External Receipt
document_type: guide
status: VERIFIED
owner: privacy
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_api.py
related_examples:
  - examples/09_redacted_external_receipt
related_specs:
  - docs/rely-on-it/privacy.md
  - docs/rely-on-it/receipt-specification.md
---
# Restricted External Receipt

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Privacy  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page derives a restricted receipt for external sharing while preserving source binding to the internal artifact.

## Trust context
Selective disclosure preserves integrity of the disclosed artifact only. It does not prove that omitted internal fields were irrelevant.

## Prerequisites
Required:
- a signed source receipt

## Minimal path
```python
public_receipt = receipt.disclose(
    include=["action", "authority", "controls", "review", "outcome", "consequence"]
)
```

## Expected artifact
The derived receipt gets a new receipt id, preserves signed integrity for its disclosed payload, and appends a parent reference to the source digest.

## Verify
```bash
python -m inkreceipts verify public.json
```

## Expected verification
The disclosed receipt verifies as its own signed artifact and can be checked against a disclosure manifest for source binding.

## Failure demonstration
If a disclosed field is modified after signing or the manifest digests no longer match the source and derived artifacts, verification or disclosure-manifest checks fail.

## What this establishes
- A restricted derivative can be shared without exposing the full internal receipt.
- The derivative stays cryptographically bound to the internal source digest.

## What this does not establish
- Zero-knowledge disclosure.
- Institutional trust in the receiving party.

## Production considerations
Treat the include list as policy. Review it against relying-party evidence needs rather than assuming the default public shape is sufficient.

## Related specifications
- [Privacy](../rely-on-it/privacy.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Disclosure example: `examples/09_redacted_external_receipt/main.py`
- API evidence: `tests/test_api.py`
