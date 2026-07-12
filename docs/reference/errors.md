---
title: Findings Reference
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
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/verification-algorithm.md
---
# Findings Reference

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-11` / `working-tree`

## Capability
This page documents the public verification finding codes emitted by the current implementation.

## Trust context
Finding codes are evidence about processing results, not blanket judgments about authority or institutional trust.

## Prerequisites
Required:
- access to verification output

## Minimal path
Generate or inspect `docs/generated/finding-codes.json`.

## Expected artifact
The generated file lists finding codes extracted from the current source.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The finding-code inventory stays synchronized with the implementation.

## Failure demonstration
If verification code paths change without updating the generated artifact or reference docs, the drift check fails.

## What this establishes
- Which finding codes exist in the current working tree.
- Where the codes originate in source.

## What this does not establish
- Stable cross-version error semantics beyond the compatibility policy.
- Every future message text that may accompany the code.

## Production considerations
Treat codes as the primary automation surface and human-readable text as explanatory context.

## Related specifications
- [Verification algorithm](../rely-on-it/verification-algorithm.md)
- [Compatibility policy](../rely-on-it/compatibility-policy.md)

## Integrity metadata
- Generated source: `docs/generated/finding-codes.json`
