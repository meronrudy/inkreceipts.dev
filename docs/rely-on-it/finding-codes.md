---
title: Finding Codes
document_type: normative
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/verification.md
---
# Finding Codes

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the generated inventory of finding codes emitted by the current implementation.

## Trust context
Finding codes are evidence about processing results, not blanket judgments about authority or institutional trust.

## Prerequisites
Required:
- access to verification output or generated artifacts

## Minimal path
Inspect `data/finding-codes.json` and `docs/generated/finding-codes.json`.

## Expected artifact
The generated files list finding codes extracted from the current source.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The finding-code inventory stays synchronized with the implementation.

## Failure demonstration
If verification code paths change without updating the generated artifact set, the docs drift check fails.

## What this establishes
- Which finding codes exist in the current working tree.
- Which codes are safe to automate against in the current line.

## What this does not establish
- Stable semantics across future major versions.
- Every exact human-readable message string.

## Production considerations
Use codes as the automation surface and human-readable text as explanatory context.

## Related specifications
- [Verification](verification.md)
- [Reference errors](../reference/errors.md)

## Integrity metadata
- Canonical source: `data/finding-codes.json`
