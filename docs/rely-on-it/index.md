---
title: Rely on It
document_type: normative
status: NORMATIVE
owner: protocol
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_generated_artifacts.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/reference/index.md
---
# Rely on It

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This section defines the protocol, trust, compatibility, privacy, and reference boundaries a third party would need before relying on artifacts produced by the SDK.

## Trust context
These pages define what the repo claims normatively. They do not create institutional trust by themselves.

## Prerequisites
Required:
- a working understanding of the local receipt and verification flow

## Minimal path
- [Receipt specification](receipt-specification.md)
- [Underwriting profile](underwriting-profile.md)
- [Verification](verification.md)
- [Trust model](trust-model.md)
- [Signatures](signatures.md)
- [Canonicalization](canonicalization.md)
- [Threat model](threat-model.md)
- [Compatibility](compatibility.md)
- [Privacy](privacy.md)
- [Conformance](conformance.md)
- [Finding codes](finding-codes.md)
- [AI risk profile](ai-risk-profile.md)

## Expected artifact
The section defines the current protocol boundary without requiring readers to infer behavior from the Python implementation alone.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The generated references, schemas, and finding-code inventories remain synchronized with the current implementation and examples.

## Failure demonstration
If public docs require reading the Python source to understand the receipt contract, canonicalization, or findings, the public protocol boundary is incomplete.

## What this establishes
- The current normative receipt, verification, trust, privacy, and compatibility boundaries.
- Which surfaces are stable enough to automate against.

## What this does not establish
- Hosted trust networks.
- Production adoption evidence across many codebases.
- Mandatory hardware-backed or cloud-managed trust.

## Production considerations
Treat this section and the generated reference outputs together. A single schema or example is not enough to define the behavior contract.

## Related specifications
- [Reference](../reference/index.md)
- [Conformance](conformance.md)

## Integrity metadata
- Generated artifacts: `docs/generated/`, `data/generated/`, `public/generated/`
