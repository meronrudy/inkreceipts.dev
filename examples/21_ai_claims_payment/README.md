---
title: Example 21 AI Claims Payment
document_type: guide
status: VERIFIED
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: ai-risk-receipt/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/test_ai_risk_examples.py
related_examples:
  - examples/21_ai_claims_payment
related_specs:
  - content/specifications/ai-risk-profile.mdx
---
# Example 21 AI Claims Payment

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `ai-risk-receipt/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example records an AI-assisted claims payment recommendation, a human-approved payment, and a later dispute receipt for reconstruction.

## Trust context
The chain shows model traceability and human approval data, but it still distinguishes those facts from institutional trust and legal authority.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes recommendation, payment, and dispute receipts plus a valid chain file and an invalid chain file.

## Verify
```bash
inkreceipts verify-chain artifacts/claim-payment-chain.json
inkreceipts verify-chain artifacts/claim-payment-chain-invalid.json
```

## Expected verification
The valid chain passes and the invalid chain fails with a parent-digest mismatch.

## Failure demonstration
The invalid chain corrupts the recorded parent digest for the payment receipt.

## What this establishes
- A Lloyd’s-relevant claims sequence can be reconstructed from chained receipts.
- Chain verification keeps sequencing and digest failures separate from signer trust semantics.

## What this does not establish
- That the payment decision was correct.
- That the claim evidence was truthful.
- That the payer had legal authority outside the receipt itself.

## Production considerations
Claims-specific actions are draft workflow helpers for the hardening release and remain outside current independent-protocol claims.

## Related specifications
- [AI Risk Profile](../../content/specifications/ai-risk-profile.mdx)

## Integrity metadata
- Example source: `examples/21_ai_claims_payment/main.py`
