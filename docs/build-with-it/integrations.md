---
title: Integrations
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
  - examples/10_fastapi_integration
related_specs:
  - docs/rely-on-it/compatibility-policy.md
---
# Integrations

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This guide places receipt capture inside an existing application boundary without introducing a new workflow engine.

## Trust context
Framework integration preserves the same signing and verification boundaries as the core SDK. It does not add hosted trust services.

## Prerequisites
Required:
- an existing application function that produces an underwriting decision

Optional:
- FastAPI via `pip install -e ".[fastapi]"`

## Minimal path
Wrap the decision point that already exists in your application and issue a receipt from the public API with fewer than twenty integration lines.

## Expected artifact
The application continues to own business logic while the SDK emits receipts as portable evidence artifacts.

## Verify
Run the example in `examples/10_fastapi_integration` and verify the emitted receipt with the CLI.

## Expected verification
The emitted receipt passes the same verification checks as a standalone example.

## Failure demonstration
If the emitted receipt is altered in storage or transit, downstream verification fails without requiring the application to detect the mutation itself.

## What this establishes
- The SDK fits inside existing service boundaries.
- Verification remains independent of the framework.

## What this does not establish
- That the framework or route handler is itself durable or trustworthy.
- That application traces are equivalent to receipts.

## Production considerations
Keep receipts distinct from telemetry. Store `trace_id`, `span_id`, or route context only if your profile requires them.

## Related specifications
- [Compatibility policy](../rely-on-it/compatibility-policy.md)
- [Receipt specification](../rely-on-it/receipt-specification.md)

## Integrity metadata
- Example source: `examples/10_fastapi_integration`
- Integration tests: `tests/test_examples.py`
