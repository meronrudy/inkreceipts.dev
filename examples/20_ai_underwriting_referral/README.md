---
title: Example 20 AI Underwriting Referral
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
  - examples/20_ai_underwriting_referral
related_specs:
  - content/specifications/ai-risk-profile.mdx
---
# Example 20 AI Underwriting Referral

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `ai-risk-receipt/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example records an AI-assisted underwriting referral using the existing Ink Receipts envelope plus the draft AI-risk extension fields.

## Trust context
The example separates integrity, signer identity, institutional trust, authority, and evidence completeness. It does not overclaim on legal authority or model correctness.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes:

- a valid referral receipt
- an incomplete-evidence referral receipt
- a tampered referral receipt

## Verify
```bash
inkreceipts verify artifacts/ai-underwriting-referral.json
inkreceipts verify artifacts/ai-underwriting-referral-incomplete.json
inkreceipts verify artifacts/ai-underwriting-referral-tampered.json
```

## Expected verification
The valid receipt passes, the incomplete receipt warns, and the tampered receipt fails integrity verification.

## Failure demonstration
The tampered artifact changes the referral destination after signing and must fail.

## What this establishes
- The SDK can carry draft AI-risk metadata without introducing a second protocol.
- Evidence completeness can be reported separately from cryptographic integrity.

## What this does not establish
- That the referral was legally authorized.
- That the cited evidence was truthful.
- That the model or controls were effective.

## Production considerations
Treat the AI-risk profile as draft demo surface until independent protocol evidence expands to cover it.

## Related specifications
- [AI Risk Profile](../../content/specifications/ai-risk-profile.mdx)

## Integrity metadata
- Example source: `examples/20_ai_underwriting_referral/main.py`
