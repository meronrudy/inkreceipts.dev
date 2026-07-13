---
title: Replay
document_type: guide
status: VERIFIED
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_api.py
related_examples:
  - examples/06_complete_chain
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Replay

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This guide reconstructs a public API call and structured receipt data from an existing artifact.

## Trust context
Replay reflects the recorded payload. It does not prove that the surrounding application logic was complete or correct.

## Prerequisites
Required:
- a receipt artifact

## Minimal path
```bash
python -m inkreceipts replay receipt.json
```

## Expected artifact
Replay returns action, actor, authority, evidence, controls, review, outcome, consequence, and copyable Python and CLI snippets.

## Verify
Run `python -m inkreceipts replay receipt.json` and compare the structured fields to the original receipt.

## Expected verification
The replayed structured fields match the signed payload fields for file-based artifacts and inline JSON inputs.

## Failure demonstration
Replay still requires the core receipt sections and structured lists it reconstructs. If `outcome`, `actor`, `authority`, `review`, `consequence`, `evidence`, or `controls` are missing, replay exits with a deterministic usage error instead of an internal exception.

## What this establishes
- Which public inputs would reproduce an equivalent receipt payload.
- Which structured fields were preserved in the artifact.

## What this does not establish
- That replaying the snippet reproduces the same external side effects.
- That the original application made no additional decisions outside the receipt.

## Production considerations
Treat replay as debugging and incident-analysis support, not execution orchestration.

## Related specifications
- [Receipt specification](../rely-on-it/receipt-specification.md)
- [Verification](../rely-on-it/verification.md)

## Integrity metadata
- API evidence: `tests/test_api.py`
- Example source: `examples/06_complete_chain`
