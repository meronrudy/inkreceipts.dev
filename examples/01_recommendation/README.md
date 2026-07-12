---
title: Example 01 Recommendation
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
  - tests/test_examples.py
related_examples:
  - examples/01_recommendation
related_specs:
  - docs/build-with-it/underwriting-patterns.md
---
# Example 01 Recommendation

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example emits a signed underwriting recommendation receipt.

## Trust context
The recommendation is signed locally and carries a self-asserted signer identity only.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `recommendation.json`.

## Verify
```bash
inkreceipts verify artifacts/recommendation.json
```

## Expected verification
The receipt passes verification before mutation.

## Failure demonstration
Change the signed `outcome.decision` field and verify again.

## What this establishes
- A recommendation can be expressed as a portable signed receipt.

## What this does not establish
- That the recommendation was correct or relied upon.

## Production considerations
Keep recommendation logic in the host system and use the receipt as evidence output.

## Related specifications
- [Underwriting patterns](../../docs/build-with-it/underwriting-patterns.md)

## Integrity metadata
- Example source: `examples/01_recommendation/main.py`
