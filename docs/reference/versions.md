---
title: Versions
document_type: reference
status: VERIFIED
owner: developer-experience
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
  - docs/rely-on-it/compatibility.md
---
# Versions

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page defines the current package version, schema lineage, and declared runtime compatibility.

## Trust context
Version metadata describes the current line only. It does not guarantee forward compatibility or production hardening.

## Prerequisites
Required:
- access to generated version metadata

## Minimal path
Inspect `data/generated/version-matrix.json` and the package metadata in `pyproject.toml`.

## Expected artifact
The generated version matrix lists the package version, schema version, and declared Python support for the current line.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
Generated version artifacts stay synchronized with package metadata.

## Failure demonstration
The current package metadata, CI matrix, and generated version artifacts align on Python `3.11+`.

## What this establishes
- Which versions are declared in metadata.
- Which Python versions are intentionally supported by the current line.

## What this does not establish
- Cross-version migration guarantees by itself.
- That every environment carries the Node/npm toolchain.

## Production considerations
Read version metadata and observed runtime behavior together when setting support policy or CI matrices.

## Related specifications
- [Compatibility](../rely-on-it/compatibility.md)
- [Reference CLI](cli.md)

## Integrity metadata
- Generated source: `data/generated/version-matrix.json`
