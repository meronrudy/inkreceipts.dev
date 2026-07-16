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
  - docs/rely-on-it/verification.md
  - docs/rely-on-it/trust-model.md
---
# Ink Receipts

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

What do you need to do?

- [Install the local SDK](docs/prove-it/install.md)
- [Run the proof loop](docs/prove-it/index.md)
- [Issue an underwriting receipt](docs/build-with-it/recommendation.md)
- [Attach WGS84 geodesic calculations](docs/build-with-it/geospatial.md)
- [Link an underwriting chain](docs/build-with-it/chains.md)
- [Share a restricted receipt](docs/prove-it/external-receipt.md)
- [Read the protocol and references](docs/rely-on-it/index.md)

## Capability
This repository gives an underwriting engineer a local SDK, examples, docs, and generated artifacts for signed underwriting decision receipts.

## Trust context
The default examples use a local development key. Signer identity is self-asserted, institutional trust is not established, and revocation is not checked. The repo does not ship a hosted trust service, organization registry, or workflow control plane.

## Prerequisites
Required:
- Python `3.11+`
- `pip`

Development-only:
- a clean virtual environment
- `npm` only if you need the docs site or TypeScript verifier surfaces

Production-only:
- a signer that is not a local development key

## Minimal path
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m inkreceipts demo underwriting --out receipts
python -m inkreceipts verify receipts/underwriting-quote.json
python -m inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
python -m inkreceipts verify receipts/underwriting-quote-tampered.json
```

Windows PowerShell activation:

```powershell
.venv\Scripts\Activate.ps1
```

## Expected artifact
The demo writes an underwriting quote receipt to `receipts/underwriting-quote.json` and a supporting chain to `receipts/underwriting-chain.json`. The receipt records action, actor, authority, evidence, controls, review state, outcome, consequence, signature metadata, trust context, and optional WGS84 geospatial context.

## Verify
```bash
python -m inkreceipts verify receipts/underwriting-quote.json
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
python -m inkreceipts tamper receipts/underwriting-quote.json --set outcome.premium=12000.00
python -m inkreceipts verify receipts/underwriting-quote-tampered.json
```

Expected failure:
- `Payload integrity: FAIL`
- `Signature validity: FAIL`
- `Changed path: outcome.premium`

## What this establishes
- The observed payload matches the signed payload before tampering.
- The signature verifies against the supplied public key.
- The demo receipt conforms to the current receipt and underwriting-profile contract.

## What this does not establish
- That the underwriting evidence was truthful.
- That the signer held legal authority.
- That the signer belongs to a trusted institution.
- That the decision was fair, compliant, or correctly priced.

## Production considerations
Use the repo examples for local proof and CI regression. Replace the development key before using receipts in a production control path. Use `python scripts/check_repository.py` as the repo-wide gate when Python `3.11+`, Node `22`, and npm are available.

## Related specifications
- [Verification](docs/rely-on-it/verification.md)
- [Trust model](docs/rely-on-it/trust-model.md)
- [Underwriting profile](docs/rely-on-it/underwriting-profile.md)

## Integrity metadata
- Source examples: `examples/00_five_minute_proof`, `examples/01_recommendation`
- Docs site source: `app/`, `content/`, `lib/site/`
- Generated outputs: `public/generated/`, `data/generated/`
- Schemas: `schemas/receipt-v0.1.json`, `schemas/underwriting-profile-v0.1.json`
- Compatibility note: legacy repo-root packages were quarantined to historical storage, so clean-clone imports resolve through the canonical `src/` package only

## SDK consumption by external applications

The `inkreceipts` SDK is designed to be consumed by external applications such as BLKBXS, MAND8, and DUE. These applications import the core receipt primitives from the SDK:

```python
from inkreceipts import InkReceipt, sign_receipt, verify_receipt
```

### BLKBXS (Insurance Advice)
BLKBXS uses the SDK to issue, verify, and tamper-demonstrate underwriting receipts for insurance advice scenarios. See `examples/blkbxs_insurance_advice/` for a complete example.

### MAND8 (Banking Control)
MAND8 uses the SDK to implement banking control logic, issue, verify, and tamper-demonstrate underwriting receipts for banking scenarios. See `examples/mand8_banking_control/` for a complete example.

### DUE (Legal Review)
DUE uses the SDK to implement legal review logic, issue, verify, and tamper-demonstrate underwriting receipts for legal review scenarios. See `examples/due_legal_review/` for a complete example.

Each application folder demonstrates how to:
- Generate receipts using the SDK's signing primitives
- Verify receipts using the SDK's verification primitives
- Demonstrate tamper detection
- Integrate with the SDK's trust model and schema validation
