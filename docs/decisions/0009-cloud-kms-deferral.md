---
title: ADR 0009 Cloud and Trust Network Deferral
document_type: decision
status: VERIFIED
owner: product
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests: []
related_examples: []
related_specs:
  - docs/rely-on-it/trust-model.md
---
# ADR 0009 Cloud and Trust Network Deferral

## Status
Accepted.

## Context
Hosted key management, organization registries, and trust networks are separate product lines with different operating models.

## Decision
Defer hosted KMS implementations, managed trust services, and registry-backed identity to later products while preserving signer interfaces now.

## Alternatives considered
- partial hosted platform scope in the local SDK milestone

## Consequences
The local SDK remains installable and useful without a service dependency. Trust claims stay narrow and explicit.

## Evidence
`docs/rely-on-it/trust-model.md`

## Review trigger
Review when a dedicated hosted product charter is approved.
