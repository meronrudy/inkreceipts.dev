---
title: Example 00 Five-Minute Proof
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
  - examples/00_five_minute_proof
related_specs:
  - docs/prove-it/five-minute-proof.md
---
# Example 00 Five-Minute Proof

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This example runs the shortest end-to-end demo path: issue, verify, tamper, and verify failure.

## Trust context
Identity is self-asserted, institutional trust is not established, and revocation is not checked.

## Prerequisites
Required:
- `pip install -e ".[dev]"`

## Minimal path
```bash
python main.py artifacts
```

## Expected artifact
The example writes a signed quote receipt, a supporting chain artifact, and a tampered receipt.

## Verify
```bash
inkreceipts verify artifacts/underwriting-quote.json
```

## Expected verification
The original receipt passes verification and the tampered receipt fails.

## Failure demonstration
The example mutates `outcome.premium` and re-runs verification on the tampered file.

## What this establishes
- The local proof loop works from one directory.

## What this does not establish
- Institutional trust in the signer.

## Production considerations
Use this as an activation path and CI smoke test, not as a production signer policy.

## Related specifications
- [Five-minute proof](../../docs/prove-it/five-minute-proof.md)

## Integrity metadata
- Example source: `examples/00_five_minute_proof/main.py`
