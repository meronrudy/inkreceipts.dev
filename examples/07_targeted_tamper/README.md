---
title: Example 07 Targeted Tamper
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
  - examples/07_targeted_tamper
related_specs:
  - docs/prove-it/tamper-test.md
---
# Example 07 Targeted Tamper

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example mutates one signed field and shows the verifier reporting the exact change.

## Trust context
The example establishes detection of mutation only. It does not identify who performed the change.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `quote.json` and `quote-tampered.json`.

## Verify
```bash
inkreceipts verify artifacts/quote-tampered.json
```

## Expected verification
The verifier reports `FAIL` with `Changed path: outcome.premium`.

## Failure demonstration
This example is the failure demonstration.

## What this establishes
- Field-level tamper evidence for a material underwriting field.

## What this does not establish
- The source of the mutation.

## Production considerations
Keep targeted tamper examples in CI whenever verification logic changes.

## Related specifications
- [Tamper test](../../docs/prove-it/tamper-test.md)

## Integrity metadata
- Example source: `examples/07_targeted_tamper/main.py`
