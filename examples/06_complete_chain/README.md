---
title: Example 06 Complete Chain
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
  - examples/06_complete_chain
related_specs:
  - docs/build-with-it/chains.md
---
# Example 06 Complete Chain

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example emits a recommendation, referral, override, quote, and bind chain.

## Trust context
The chain proves only the signed linkage between artifacts, not the completeness of the surrounding workflow.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
Five linked receipt files and `chain.json` are written to the target directory.

## Verify
```bash
inkreceipts verify-chain artifacts/chain.json
```

## Expected verification
Each artifact passes verification before mutation and records parent references in its signed payload.

## Failure demonstration
Change a parent digest or any signed child field and re-run verification.

## What this establishes
- The SDK can preserve a signed underwriting sequence.

## What this does not establish
- That no external workflow events occurred outside the chain.

## Production considerations
Use the chain for evidence and replay support, not as a workflow engine.

## Related specifications
- [Chains](../../docs/build-with-it/chains.md)

## Integrity metadata
- Example source: `examples/06_complete_chain/main.py`
