---
title: Example 04 Override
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
  - examples/04_override
related_specs:
  - docs/build-with-it/underwriting-patterns.md
---
# Example 04 Override

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example records a human override against a prior referral.

## Trust context
The receipt captures who claimed the override and why. It does not prove the override was justified.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `override.json` linked to a prior referral.

## Verify
```bash
inkreceipts verify artifacts/override.json
```

## Expected verification
The receipt passes verification before mutation.

## Failure demonstration
Change the override reason code or parent reference and verify again.

## What this establishes
- A human override can be sealed as a separate receipt with parent linkage.

## What this does not establish
- That the override decision was correct.

## Production considerations
Keep reviewer identity and reason codes explicit so downstream audits can interpret the override claim.

## Related specifications
- [Underwriting patterns](../../docs/build-with-it/underwriting-patterns.md)

## Integrity metadata
- Example source: `examples/04_override/main.py`
