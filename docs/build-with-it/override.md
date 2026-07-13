---
title: Override Receipts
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
  - examples/04_override
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# Override Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Underwriting Domain  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page records an explicit override with reviewer identity, reason code, and signed parent linkage.

## Trust context
The receipt preserves the override claim. It does not prove the override was justified.

## Prerequisites
Required:
- a prior referral or equivalent parent reference

## Minimal path
```python
import inkreceipts

receipt = inkreceipts.override(...)
```

## Expected artifact
The override receipt captures reviewer fields, reason code, and lineage to the prior artifact.

## Verify
```bash
python -m inkreceipts verify artifacts/override.json
```

## Expected verification
The receipt passes verification before mutation and exposes failures if reviewer or parent fields are altered.

## Failure demonstration
Change the override reason code or the parent digest after signing and verification fails.

## What this establishes
- Overrides remain visible rather than being merged into a later quote.
- Human accountability fields can be sealed in the receipt.

## What this does not establish
- That the override met policy or regulatory requirements.
- That the reviewer identity is externally trusted.

## Production considerations
Record explicit reviewer identity and rationale whenever an override changes downstream reliance.

## Related specifications
- [Underwriting profile](../rely-on-it/underwriting-profile.md)
- [Trust model](../rely-on-it/trust-model.md)

## Integrity metadata
- Example source: `examples/04_override/main.py`
- Workflow coverage: `tests/test_workflows.py`
