---
title: Documentation Index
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
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/receipt-specification.md
---
# Documentation Index

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-11` / `working-tree`

## Capability
This index routes readers to proof, implementation, and protocol material without mixing activation, integration, and reliance concerns.

## Trust context
Layer 1 pages assume local development signing by default. Layer 3 pages define what must hold before stronger institutional claims are made.

## Prerequisites
Required:
- a checked-out repository
- Python `3.10+`

Optional:
- a clean venv for running examples

## Minimal path
- [Prove It](prove-it/five-minute-proof.md)
- [Build With It](build-with-it/receipt-model.md)
- [Rely On It](rely-on-it/receipt-specification.md)
- [Reference](reference/cli.md)
- [Decisions](decisions/0001-canonical-inkreceipts.md)

## Expected artifact
The docs tree separates activation, implementation, and normative protocol behavior into distinct pages with stable metadata and linked evidence.

## Verify
```bash
python scripts/check_docs.py
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
- metadata presence check passes
- generated artifact drift check passes
- every canonical page exposes a failure path and limitations

## Failure demonstration
If a page is missing front matter, a required section, or a linked example, `python scripts/check_docs.py` exits nonzero and reports the file and missing evidence.

## What this establishes
- The repository docs follow a single proof-carrying structure.
- Canonical pages are versioned and owned.
- Generated reference artifacts are checked for drift.

## What this does not establish
- That every future page will remain verified without CI.
- That experimental material is stable.
- That historical material reflects current behavior.

## Production considerations
Readers integrating the SDK should start with Layer 1, then move to Layer 2 integration guides and Layer 3 protocol definitions as their assurance needs increase.

## Related specifications
- [Receipt specification](rely-on-it/receipt-specification.md)
- [Trust model](rely-on-it/trust-model.md)
- [Compatibility policy](rely-on-it/compatibility-policy.md)

## Integrity metadata
- Capability registry: `docs/capabilities/index.yaml`
- Generated artifacts: `docs/generated/`
- Example roots: `examples/`
