---
title: Quote Receipts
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
  - tests/test_workflows.py
related_examples:
  - examples/02_straight_through_quote
related_specs:
  - docs/rely-on-it/underwriting-profile.md
---
# Quote Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page issues a quote receipt with deterministic monetary values and signed underwriting context.

## Trust context
The quote payload can prove what was signed, not whether the premium or limit was commercially correct.

## Prerequisites
Required:
- quote inputs including premium, limit, authority, and evidence

## Minimal path
```python
import inkreceipts

receipt = inkreceipts.quote(...)
```

## Expected artifact
The emitted quote includes decimal-safe premium and limit values, consequence fields, and an integrity block.

## Verify
```bash
python -m inkreceipts verify artifacts/quote.json
```

## Expected verification
The quote receipt passes verification before tampering and exposes changed financial fields when tampered.

## Failure demonstration
Change `outcome.premium` or `outcome.limit` after signing and the verifier reports the changed path.

## What this establishes
- The SDK can preserve a consequential quote as a signed artifact.
- Monetary values round-trip as explicit serialized decimals.

## What this does not establish
- That the quote is fair, compliant, or final.
- That downstream binding or policy administration occurred.

## Production considerations
Keep quote issuance logic in the host system and use the receipt to seal the event boundary.

## Related specifications
- [Underwriting profile](../rely-on-it/underwriting-profile.md)
- [Verification](../rely-on-it/verification.md)

## Integrity metadata
- Example source: `examples/02_straight_through_quote/main.py`
- API evidence: `tests/test_api.py`
