---
title: Tamper Test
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
  - tests/test_cli.py
related_examples:
  - examples/07_targeted_tamper
related_specs:
  - docs/rely-on-it/verification-algorithm.md
---
# Tamper Test

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide demonstrates targeted mutation of a signed field and the resulting verification failure.

## Trust context
The test only establishes integrity failure. It does not establish why the field changed or who changed it.

## Prerequisites
Required:
- an existing signed receipt

## Minimal path
```bash
inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
inkreceipts verify receipts/underwriting-quote-tampered.json
```

## Expected artifact
The tamper command writes a new mutated receipt and leaves the original signed payload unchanged, so verification can distinguish signed versus observed values.

## Verify
```bash
inkreceipts verify receipts/underwriting-quote-tampered.json
```

## Expected verification
The output must include `Payload integrity: FAIL`, `Signature validity: FAIL`, and `Changed path: outcome.premium`.

## Failure demonstration
This page is itself the failure demonstration. Use a material signed field, not an unsigned presentation field.

## What this establishes
- The verifier detects changes to signed material.
- The verifier reports the field path and the signed versus observed values.

## What this does not establish
- Who performed the mutation.
- Whether the original signed value was correct.

## Production considerations
Use targeted tamper tests as regression fixtures in CI whenever signing or canonicalization logic changes.

## Related specifications
- [Verification algorithm](../rely-on-it/verification-algorithm.md)
- [Threat model](../rely-on-it/threat-model.md)

## Integrity metadata
- Example source: `examples/07_targeted_tamper`
- Generated output: `docs/generated/verify-fail.txt`
