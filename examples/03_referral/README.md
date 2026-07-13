---
title: Example 03 Referral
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
  - examples/03_referral
related_specs:
  - docs/build-with-it/referral.md
---
# Example 03 Referral

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example records a referral receipt linked to a prior recommendation.

## Trust context
The referral records a chain claim only. It does not prove why a human accepted the referral.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `referral.json` with a parent receipt reference.

## Verify
```bash
inkreceipts verify artifacts/referral.json
```

## Expected verification
The receipt passes verification before mutation.

## Failure demonstration
Change the recorded parent digest and verify again.

## What this establishes
- The referral can be linked to a signed prior artifact.

## What this does not establish
- That the reviewer handled the referral correctly.

## Production considerations
Parent references preserve sequence evidence but do not replace workflow history.

## Related specifications
- [Referral receipts](../../docs/build-with-it/referral.md)

## Integrity metadata
- Example source: `examples/03_referral/main.py`
