---
title: FastAPI Integration
document_type: guide
status: ILLUSTRATIVE
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_examples.py
related_examples:
  - examples/10_fastapi_integration
related_specs:
  - docs/rely-on-it/compatibility.md
---
# FastAPI Integration

Status: ILLUSTRATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page shows how to place receipt issuance inside an application boundary without introducing a hosted control plane.

## Trust context
The framework changes where the SDK is called, not what the signer or verifier can prove.

## Prerequisites
Required:
- editable install
- FastAPI extra via `python -m pip install -e ".[fastapi]"`

## Minimal path
```bash
python -m pip install -e ".[fastapi]"
python examples/10_fastapi_integration/main.py artifacts
```

## Expected artifact
The example writes a receipt from application code while keeping business logic in the host app.

## Verify
```bash
python -m inkreceipts verify artifacts/fastapi-quote.json
```

## Expected verification
The emitted receipt verifies like any other local artifact.

## Failure demonstration
If the stored receipt is altered after emission, downstream verification fails even if the web framework does not detect the change.

## What this establishes
- The SDK can live inside a web service boundary.
- Verification remains independent of the framework.

## What this does not establish
- A full hosted API product.
- Framework-wide durability, tracing, or persistence guarantees.

## Production considerations
Keep receipts separate from telemetry and request logs. Store only the identifiers your profile actually needs.

## Related specifications
- [Compatibility](../rely-on-it/compatibility.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Example source: `examples/10_fastapi_integration/main.py`
- Example execution is environment-dependent on the FastAPI extra
