---
title: Detect Tampering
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
  - tests/test_cli.py
  - tests/test_workflows.py
related_examples:
  - examples/07_targeted_tamper
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/verification.md
---
# Detect Tampering

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page mutates one signed field and shows the verifier identifying the exact changed path.

## Trust context
Tamper detection proves mismatch between signed and observed payloads. It does not identify who performed the change or why.

## Prerequisites
Required:
- a signed receipt artifact

## Minimal path
```bash
python -m inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
python -m inkreceipts verify receipts/underwriting-quote-tampered.json
```

## Expected artifact
The tamper command writes a second JSON file and the follow-up verification fails.

## Verify
```bash
python -m inkreceipts verify receipts/underwriting-quote-tampered.json
```

## Expected verification
The report fails payload integrity and signature validity and includes `Changed path: outcome.premium`.

## Failure demonstration
This page is the failure demonstration. If the verifier no longer pinpoints the changed field, the key integrity proof has regressed.

## What this establishes
- Material mutation is detectable after signing.
- The report preserves enough detail for debugging and review.

## What this does not establish
- The source of the mutation.
- Protection against every operational misuse scenario.

## Production considerations
Keep a targeted tamper case in CI whenever verification logic, canonicalization, or diff rendering changes.

## Related specifications
- [Verification](../rely-on-it/verification.md)
- [Errors and findings](../reference/errors.md)

## Integrity metadata
- Tamper example: `examples/07_targeted_tamper/main.py`
- Generated failure output: `docs/generated/verify-fail.txt`
