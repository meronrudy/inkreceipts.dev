---
title: Historical Decision Log
document_type: operational
status: HISTORICAL
owner: sdk-core
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-11
related_tests:
  - tests/site/governance.test.ts
related_examples: []
related_specs:
  - content/specifications/conformance.mdx
---
# Historical Decision Log

This directory is historical only.

Canonical decision records now live in `content/decisions/` and are the only governed public decision ledger for `docs.inkreceipts.dev`.

Migration coverage is recorded in `data/decision-migration.yaml`. Each legacy ADR in this directory maps either to a canonical decision record or to an explicit reserved tombstone identifier created during the proof-ledger migration.
