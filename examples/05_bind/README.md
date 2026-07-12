---
title: Example 05 Bind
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
  - examples/05_bind
related_specs:
  - docs/build-with-it/underwriting-patterns.md
---
# Example 05 Bind

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example records a bind receipt linked to a prior quote.

## Trust context
The bind receipt records the bind claim. It does not prove external policy issuance or regulatory sufficiency.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `bind.json`.

## Verify
```bash
inkreceipts verify artifacts/bind.json
```

## Expected verification
The receipt passes verification before mutation.

## Failure demonstration
Change the binding authority or subjectivity list and verify again.

## What this establishes
- A bind event can be linked to a prior quote artifact.

## What this does not establish
- That the policy was issued or relied upon by another organization.

## Production considerations
Use bind receipts as a durable event boundary, not as a substitute for policy records.

## Related specifications
- [Underwriting patterns](../../docs/build-with-it/underwriting-patterns.md)

## Integrity metadata
- Example source: `examples/05_bind/main.py`
