---
title: BLKBXS Insurance Advice Example
document_type: guide
status: VERIFIED
owner: blkbxs
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-15
related_tests:
  - tests_v2/test_signing_verification.py
related_examples:
  - examples/00_five_minute_proof
  - examples/01_recommendation
related_specs:
  - docs/rely-on-it/verification.md
  - docs/rely-on-it/trust-model.md
---

# BLKBXS Insurance Advice Example

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: BLKBXS  
Last verified: `2026-07-15` / `working-tree`

## Capability
This example demonstrates the BLKBXS (insurance/advice receipt) workflow using the inkreceipts SDK. It shows how to issue, verify, and tamper-demonstrate underwriting receipts for insurance advice scenarios.

## Trust context
Identity is self-asserted using the local development key. Institutional trust is not established, and revocation is not checked.

## Prerequisites
Required:
- `pip install -e ".[dev]"`

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes a signed insurance advice receipt to `artifacts/insurance-advice.json` and a supporting chain to `artifacts/insurance-chain.json`. The receipt records action, actor, authority, evidence, controls, review state, outcome, consequence, signature metadata, trust context, and optional WGS84 geospatial context.

## Verify
```bash
inkreceipts verify artifacts/insurance-advice.json
```

## Expected verification
The original receipt passes verification and the tampered receipt fails.

## Failure demonstration
The example mutates `outcome.premium` and re-runs verification on the tampered file.

## What this establishes
- The BLKBXS insurance advice receipt workflow works end-to-end
- Receipt generation, signing, and verification work correctly
- Tamper detection is functional

## What this does not establish
- That the insurance advice was truthful or compliant
- That the signer held legal authority
- That the decision was fair or correctly priced

## Related specifications
- [Verification](../../docs/rely-on-it/verification.md)
- [Trust model](../../docs/rely-on-it/trust-model.md)

## Integrity metadata
- Example source: `examples/blkbxs_insurance_advice/main.py`
- SDK consumption: `from inkreceipts import InkReceipt, sign_receipt, verify_receipt`