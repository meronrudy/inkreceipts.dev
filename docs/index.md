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
  - docs/rely-on-it/index.md
---
# Documentation Index

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This index routes readers through the current local SDK, its proof loop, its task-first integration guides, and the protocol/reference material that backs them.

## Trust context
The docs describe the repo as it behaves today: local signing by default, explicit trust limits, and no hosted trust or workflow service claims.

## Prerequisites
Required:
- a checked-out repository
- Python `3.11+`

Optional:
- a clean venv for examples and tests
- Node/npm for the docs site and TypeScript verifier only

## Minimal path
- [Prove It](prove-it/index.md)
- [Build With It](build-with-it/index.md)
- [Rely On It](rely-on-it/index.md)
- [Reference](reference/index.md)
- [Decisions](decisions/0001-canonical-inkreceipts.md)

## Expected artifact
The canonical docs, site routes, examples, and generated reference artifacts describe the same current product boundary.

## Verify
```bash
python scripts/check_docs.py
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
- metadata presence check passes
- generated artifact drift check passes
- canonical prove/build/rely/reference pages exist and link to current repo evidence

## Failure demonstration
If a canonical page is missing front matter, drops a required section, or drifts from generated artifacts, the docs checks fail. If site routes or homepage task cards point to stale paths, the docs surface is no longer coherent even if the Markdown checks still pass.

## What this establishes
- The repository docs follow one task-first information architecture.
- Canonical Markdown is the repo-facing source for prove/build/rely/reference material.
- Generated reference artifacts are checked for drift.

## What this does not establish
- That every documentation claim is backed by production adoption evidence.
- That experimental or historical pages reflect the stable product boundary.
- That the Node/npm toolchain is available everywhere this repo is checked out.

## Production considerations
Start with the proof loop, move into the task-first build guides, and only then rely on the protocol and reference sections for external-facing or automated use.

## Related specifications
- [Rely on It](rely-on-it/index.md)
- [Trust model](rely-on-it/trust-model.md)
- [Compatibility](rely-on-it/compatibility.md)

## Integrity metadata
- Capability registry: `docs/capabilities/index.yaml`
- Generated artifacts: `docs/generated/`
- Example roots: `examples/`
