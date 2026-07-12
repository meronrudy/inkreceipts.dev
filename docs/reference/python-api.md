---
title: Python API Reference
document_type: reference
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Python API Reference

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This page defines the public Python surface exposed from `inkreceipts.__all__`.

## Trust context
Public API availability does not imply protocol stability beyond the stated version and compatibility policy.

## Prerequisites
Required:
- Python import access to `inkreceipts`

## Minimal path
```python
import inkreceipts
print(sorted(inkreceipts.__all__))
```

## Expected artifact
The generated API inventory lists the symbols exported from the canonical package.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
`docs/generated/python-api.json` matches the current `__all__` export list.

## Failure demonstration
If a public symbol is added, removed, or renamed without regenerating the artifact or updating compatibility docs, the drift check fails.

## What this establishes
- Which Python symbols are currently public.
- Which helpers, models, and verifier functions are part of the surfaced SDK.

## What this does not establish
- Stability across a future major version.
- Behavior guarantees beyond the public docs and tests.

## Production considerations
Prefer generated inventories and narrative guides together: inventories show surface area, not usage guidance.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Generated source: `docs/generated/python-api.json`
