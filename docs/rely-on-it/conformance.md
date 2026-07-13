---
title: Conformance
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
  - tests/site/conformance.test.ts
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/canonicalization.md
  - docs/rely-on-it/verification.md
---
# Conformance

Status: NORMATIVE  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Protocol  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the current conformance boundary for independent verification behavior and generated test vectors.

## Trust context
Conformance proves behavioral agreement across implementations. It does not create institutional trust in the signer.

## Prerequisites
Required:
- the published conformance vectors
- an implementation of canonicalization, hashing, signature verification, and chain checks

## Minimal path
Run the TypeScript verifier against `packages/verifier-typescript/vectors/conformance-vectors.json`.

## Expected artifact
The repository carries a conformance suite for single-receipt, chain, and disclosure cases.

## Verify
Run the site conformance test and the TypeScript package conformance test when Node/npm is available.

## Expected verification
Independent verifier outputs match the published vectors for underwriting, AI-risk, malformed partial-receipt, chain, and disclosure cases.

## Failure demonstration
If an implementation diverges on malformed partial receipts, unsupported profiles, AI-risk receipts, chain continuity, or disclosure binding, the published conformance suite fails.

## What this establishes
- The repo publishes behavioral vectors for cross-implementation testing.
- Independent verification is no longer defined only by reading Python code.

## What this does not establish
- Full protocol maturity for every malformed-input edge case.
- Hosted verification infrastructure.

## Production considerations
Treat the vectors as the portable contract and review any divergence between implementations explicitly.

## Related specifications
- [Canonicalization](canonicalization.md)
- [Verification](verification.md)

## Integrity metadata
- TypeScript verifier package: `packages/verifier-typescript`
- Vectors: `packages/verifier-typescript/vectors/conformance-vectors.json`
