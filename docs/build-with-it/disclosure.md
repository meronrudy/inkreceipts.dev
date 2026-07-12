---
title: Disclosure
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
  - examples/09_redacted_external_receipt
related_specs:
  - docs/rely-on-it/privacy-model.md
---
# Disclosure

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide creates a derived receipt that preserves verification while reducing exposed evidence and actor detail.

## Trust context
Disclosure preserves integrity of the disclosed artifact. It does not prove that omitted fields were irrelevant.

## Prerequisites
Required:
- a signed source receipt

## Minimal path
```python
public_receipt = receipt.disclose(include=["action", "authority", "controls", "review", "outcome", "consequence"])
```

## Expected artifact
The disclosed receipt has a new receipt id, a parent reference to the source receipt digest, and redacted sensitive fields where excluded.

## Verify
```bash
inkreceipts verify public-receipt.json
```

## Expected verification
The disclosed receipt passes verification as its own signed artifact while preserving a link back to the source receipt digest.

## Failure demonstration
If the disclosed payload is changed after signing, verification fails in the same way as any other receipt. If a consumer expects omitted fields, they must obtain the source artifact through another channel.

## What this establishes
- The disclosed payload was signed and unmodified.
- The disclosed artifact links to a source receipt digest.

## What this does not establish
- That the disclosed fields are sufficient for every downstream decision.
- That omitted evidence was benign.

## Production considerations
Use disclosure policies conservatively and assume an external relying party may need a separate trust source for authority and identity.

## Related specifications
- [Privacy model](../rely-on-it/privacy-model.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Example source: `examples/09_redacted_external_receipt`
- Disclosure evidence: `tests/test_api.py`
