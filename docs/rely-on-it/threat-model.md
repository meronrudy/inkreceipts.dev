---
title: Threat Model
document_type: normative
status: NORMATIVE
owner: security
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
# Threat Model

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Security  
Last verified: `2026-07-11` / `working-tree`

## Capability
This page states the primary attack and failure classes the local SDK is designed to surface.

## Trust context
The current local SDK addresses payload mutation and signature mismatch. It does not provide registry-backed identity, revocation checks, or remote anchoring.

## Prerequisites
Required:
- understanding of signed payloads

## Minimal path
Run the tamper example and inspect the resulting verifier findings.

## Expected artifact
Current addressed classes:
- changed signed payload
- invalid signature
- legacy compatibility ambiguity
- missing required structural fields

## Verify
Use the generated failure output and CLI tamper test.

## Expected verification
The verifier distinguishes signed value and observed value for material field changes.

## Failure demonstration
The local SDK does not prevent key theft, signer impersonation outside its trust source, or evidence falsification at the source system.

## What this establishes
- The attacks and integrity failures the local verifier is designed to expose.

## What this does not establish
- Complete security coverage for distributed production systems.
- Any claim about the honesty of source systems.

## Production considerations
Treat the threat model as a boundary document. External trust services belong to later product lines.

## Related specifications
- [Trust model](trust-model.md)
- [Verification algorithm](verification-algorithm.md)

## Integrity metadata
- Example source: `examples/07_targeted_tamper`
