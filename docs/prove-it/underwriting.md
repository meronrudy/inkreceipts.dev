---
title: Underwriting Demo
document_type: guide
status: VERIFIED
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_cli.py
  - tests/test_workflows.py
related_examples:
  - examples/00_five_minute_proof
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/underwriting-profile.md
  - docs/rely-on-it/receipt-specification.md
---
# Underwriting Demo

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page generates the demo underwriting receipt and shows the first consequential payload shape the SDK records.

## Trust context
The demo signs locally with a development key. The receipt is portable, but institutional trust remains unestablished.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python -m inkreceipts demo underwriting --out receipts
```

## Expected artifact
The command writes `receipts/underwriting-quote.json` and `receipts/underwriting-chain.json`.

## Verify
```bash
python -m inkreceipts verify receipts/underwriting-quote.json
```

## Expected verification
The quote receipt passes structural validity, payload integrity, and signature validity while still reporting `SELF_ASSERTED` identity and `NOT_ESTABLISHED` institutional trust.

## Failure demonstration
If the demo cannot emit the quote receipt or the emitted artifact fails immediate verification, the local onboarding loop is broken.

## What this establishes
- The SDK can emit an underwriting-native receipt with actor, authority, evidence, controls, review, outcome, consequence, parents, and integrity metadata.
- The demo chain preserves parent linkage as signed data.

## What this does not establish
- That the premium or limit is commercially correct.
- That local signing semantics are enough for external reliance.

## Production considerations
Use the demo as activation and regression evidence. Do not treat the development key as a production signer.

## Related specifications
- [Underwriting profile](../rely-on-it/underwriting-profile.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Demo example: `examples/00_five_minute_proof/main.py`
- Generated receipt artifact: `public/generated/receipt-v0.1.json`
