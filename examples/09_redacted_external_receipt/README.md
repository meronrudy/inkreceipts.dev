---
title: Example 09 Redacted External Receipt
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
  - examples/09_redacted_external_receipt
related_specs:
  - docs/build-with-it/disclosure.md
---
# Example 09 Redacted External Receipt

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example derives a restricted receipt suitable for external sharing.

## Trust context
The disclosed receipt preserves integrity of the disclosed fields only.

## Prerequisites
Required:
- editable install

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes `source.json`, `public.json`, and `disclosure-manifest.json`.

## Verify
```bash
inkreceipts verify artifacts/public.json
```

## Expected verification
The public receipt passes verification and carries a parent link to the source receipt digest.

## Failure demonstration
Change a disclosed field and verify again. Verification must fail.

## What this establishes
- A disclosed derivative can be signed as its own artifact.

## What this does not establish
- That omitted source fields were irrelevant to the relying party.

## Production considerations
Use explicit include lists and review them with the relying party’s evidence expectations.

## Related specifications
- [Disclosure](../../docs/build-with-it/disclosure.md)

## Integrity metadata
- Example source: `examples/09_redacted_external_receipt/main.py`
