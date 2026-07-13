---
title: Bind Receipts
document_type: guide
status: VERIFIED
owner: underwriting-domain
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_workflows.py
related_examples:
  - examples/05_bind
related_specs:
  - docs/rely-on-it/underwriting-profile.md
  - docs/rely-on-it/receipt-specification.md
---
# Bind Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Underwriting Domain  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page records the binding event as its own signed artifact with inherited lineage.

## Trust context
The receipt records the bind claim. It does not prove policy issuance, servicing, or external reliance.

## Prerequisites
Required:
- a prior quote or equivalent parent reference

## Minimal path
```python
import inkreceipts

receipt = inkreceipts.bind(...)
```

## Expected artifact
The bind receipt captures subjectivities, parent linkage, and the bind consequence in signed data.

## Verify
```bash
python -m inkreceipts verify artifacts/bind.json
```

## Expected verification
The bind artifact passes verification before mutation and preserves the chain back to its quote.

## Failure demonstration
Change subjectivities, authority, or parent linkage after signing and verification fails.

## What this establishes
- Binding is preserved as its own consequential receipt.
- The chain can extend through the bind event.

## What this does not establish
- That downstream policy systems accepted the event.
- That the bind was legally effective.

## Production considerations
Use bind receipts as event evidence, not as a replacement for policy records or servicing workflows.

## Related specifications
- [Chains](chains.md)
- [Underwriting profile](../rely-on-it/underwriting-profile.md)

## Integrity metadata
- Example source: `examples/05_bind/main.py`
- Workflow coverage: `tests/test_workflows.py`
