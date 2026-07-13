---
title: AI Risk Profile
document_type: normative
status: EXPERIMENTAL
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: ai-risk-receipt-v0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_ai_risk_examples.py
related_examples:
  - examples/20_ai_underwriting_referral
  - examples/21_ai_claims_payment
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# AI Risk Profile

Status: EXPERIMENTAL  
Applies to: `inkreceipts 0.5.x`  
Profile: `ai-risk-receipt-v0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the draft AI-risk extension fields carried inside the existing Ink Receipts envelope.

## Trust context
The profile extends what is recorded about exposure, uncertainty, and dependencies. It does not prove model quality, fairness, or legal sufficiency.

## Prerequisites
Required:
- a receipt using the `ai-risk-receipt-v0.1` profile

## Minimal path
Inspect the AI-risk examples and generated schema for exposure, uncertainty, and dependency fields.

## Expected artifact
AI-risk receipts remain normal signed receipts while adding draft profile-specific fields.

## Verify
```bash
python -m pytest -q tests/test_ai_risk_examples.py
```

## Expected verification
The current AI-risk examples pass, warn, or fail according to their evidence completeness and integrity state.

## Failure demonstration
The surface is still draft. It is documented from current example behavior rather than from a frozen public protocol commitment.

## What this establishes
- The current repo can carry draft AI-risk metadata inside the receipt envelope.
- Evidence completeness can remain separate from integrity even in AI-assisted examples.

## What this does not establish
- A stable v1 AI-risk protocol.
- Any claim that the examples are production-grade domain coverage.

## Production considerations
Treat the AI-risk profile as experimental until conformance and independent implementation evidence are expanded around it.

## Related specifications
- [Receipt specification](receipt-specification.md)
- [Verification](verification.md)

## Integrity metadata
- Schema: `schemas/ai-risk-profile-v0.1.json`
- Example evidence: `tests/test_ai_risk_examples.py`
