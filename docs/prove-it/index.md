---
title: Prove It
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
  - tests/test_examples.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/verification.md
  - docs/rely-on-it/trust-model.md
---
# Prove It

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This section gives the shortest executable path from installation to an explicit verification failure.

## Trust context
The proof loop is local. It uses development signing, self-asserted identity, no institutional trust, and no revocation check.

## Prerequisites
Required:
- Python `3.11+`
- editable install from the repository root

Optional:
- Node/npm only if you also need the docs site toolchain

## Minimal path
- [Install](install.md)
- [Run the underwriting demo](underwriting.md)
- [Verify one receipt](verify.md)
- [Detect tampering](tamper.md)
- [Share a restricted external receipt](external-receipt.md)

## Expected artifact
You end with a signed receipt, a passing verification report, and a failing verification report that identifies the changed path.

## Verify
```bash
python -m inkreceipts demo underwriting --out receipts
python -m inkreceipts verify receipts/underwriting-quote.json
python -m inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
python -m inkreceipts verify receipts/underwriting-quote-tampered.json
```

## Expected verification
The untampered receipt passes. The tampered receipt fails and reports `Changed path: outcome.premium`.

## Failure demonstration
If the CLI cannot issue, verify, tamper, and re-verify the demo artifact, the primary onboarding thesis is broken.

## What this establishes
- A new engineer can reach the local proof loop without hosted services.
- Integrity failure is visible and field-specific.

## What this does not establish
- That the signer belongs to a trusted institution.
- That the underwriting decision was correct, fair, or compliant.

## Production considerations
Treat this section as activation and regression evidence. Replace the default signer before any production control-path use.

## Related specifications
- [Verification](../rely-on-it/verification.md)
- [Trust model](../rely-on-it/trust-model.md)

## Integrity metadata
- Demo example: `examples/00_five_minute_proof`
- Generated outputs: `docs/generated/demo-output.txt`, `docs/generated/verify-pass.txt`, `docs/generated/verify-fail.txt`
