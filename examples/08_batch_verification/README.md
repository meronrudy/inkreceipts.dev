---
title: Example 08 Batch Verification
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
  - examples/08_batch_verification
related_specs:
  - docs/reference/cli.md
---
# Example 08 Batch Verification

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example verifies multiple receipt artifacts in one directory.

## Trust context
Batch verification preserves the same trust limits as single-receipt verification.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes multiple receipt files and prints their verification statuses.

## Verify
```bash
inkreceipts verify-batch artifacts
```

## Expected verification
All generated receipts pass verification before tampering.

## Failure demonstration
Mutate one batch item and rerun verification. The batch output must show only that item as failing.

## What this establishes
- The batch verifier can report per-artifact verification outcomes.

## What this does not establish
- Any ordering or completeness guarantees for the batch.

## Production considerations
Use batch verification for CI fixtures and artifact audits.

## Related specifications
- [CLI reference](../../docs/reference/cli.md)

## Integrity metadata
- Example source: `examples/08_batch_verification/main.py`
