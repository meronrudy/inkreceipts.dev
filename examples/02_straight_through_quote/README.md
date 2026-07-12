---
title: Example 02 Straight Through Quote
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
  - examples/02_straight_through_quote
related_specs:
  - docs/build-with-it/underwriting-patterns.md
---
# Example 02 Straight Through Quote

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example emits a straight-through quote receipt with premium and limit values.

## Trust context
The quote is signed locally with self-asserted identity only.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `quote.json`.

## Verify
```bash
inkreceipts verify artifacts/quote.json
```

## Expected verification
The receipt passes verification before mutation.

## Failure demonstration
Change `outcome.premium` and verify again.

## What this establishes
- A quote decision with decimal financial values can be preserved and verified.

## What this does not establish
- That the quoted premium was appropriate.

## Production considerations
Use stringified decimal values for money and limits throughout the integration.

## Related specifications
- [Receipt model](../../docs/build-with-it/receipt-model.md)

## Integrity metadata
- Example source: `examples/02_straight_through_quote/main.py`
