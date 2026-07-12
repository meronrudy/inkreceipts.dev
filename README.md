---
title: Ink Receipts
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
  - tests/test_documentation.py
  - tests/test_examples.py
  - tests/test_generated_artifacts.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - content/specifications/verification.mdx
  - content/specifications/trust-model.mdx
---
# Ink Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

What do you need to prove?

- [Issue an underwriting receipt](content/guides/prove/underwriting.mdx)
- [Verify a receipt](content/guides/prove/verify.mdx)
- [Detect tampering](content/guides/prove/tamper.mdx)
- [Link an underwriting chain](content/guides/build/chains.mdx)
- [Share a restricted receipt](content/guides/build/disclosure.mdx)
- [Implement an independent verifier](content/specifications/conformance.mdx)

## Capability
This repository gives an underwriting engineer the shortest path to a signed, portable, independently verifiable decision receipt.

## Trust context
The default examples use a local development key. Signer identity is self-asserted, institutional trust is not established, and revocation is not checked.

## Prerequisites
Required:
- Python `3.10+`
- `pip`

Development-only:
- a clean virtual environment

Production-only:
- a signer that is not a local development key

## Minimal path
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
npm install
python scripts/check_repository.py
inkreceipts demo underwriting --out receipts
inkreceipts verify receipts/underwriting-quote.json
inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
inkreceipts verify receipts/underwriting-quote-tampered.json
```

Windows PowerShell activation:

```powershell
.venv\Scripts\Activate.ps1
```

## Expected artifact
The demo writes an underwriting quote receipt to `receipts/underwriting-quote.json` and a supporting chain to `receipts/underwriting-chain.json`. The receipt records action, actor, authority, evidence, controls, review state, outcome, consequence, signature metadata, and trust context.

## Verify
```bash
inkreceipts verify receipts/underwriting-quote.json
```

## Expected verification
Source artifact: [`public/generated/verify-pass.txt`](public/generated/verify-pass.txt)

Expected statuses:
- `Structural validity: PASS`
- `Payload integrity: PASS`
- `Signature validity: PASS`
- `Signer identity: SELF_ASSERTED`
- `Institutional trust: NOT_ESTABLISHED`
- `Revocation status: NOT_CHECKED`

## Failure demonstration
```bash
inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
inkreceipts verify receipts/underwriting-quote-tampered.json
```

Expected failure:
- `Payload integrity: FAIL`
- `Signature validity: FAIL`
- `Changed path: outcome.premium`

## What this establishes
- The observed payload matches the signed payload before tampering.
- The signature verifies against the supplied public key.
- The receipt conforms to the current underwriting receipt schema.

## What this does not establish
- That the underwriting evidence was truthful.
- That the signer held legal authority.
- That the signer belongs to a trusted institution.
- That the decision was fair, compliant, or correctly priced.

## Production considerations
Use the repo examples for local proof and CI regression. Replace the development key before using receipts in a production control path.

## Related specifications
- [Verification](content/specifications/verification.mdx)
- [Trust model](content/specifications/trust-model.mdx)
- [Underwriting profile](content/specifications/underwriting-profile.mdx)

## Integrity metadata
- Source examples: `examples/00_five_minute_proof`
- Docs site source: `app/`, `content/`, `lib/site/`
- Generated outputs: `public/generated/`, `data/generated/`
- Schemas: `schemas/receipt-v0.1.json`, `schemas/underwriting-profile-v0.1.json`
- Compatibility note: legacy repo-root packages were quarantined to historical storage, so clean-clone imports resolve through the canonical `src/` package only
