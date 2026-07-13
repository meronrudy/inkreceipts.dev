---
title: CI and Regression Evidence
document_type: guide
status: VERIFIED
owner: developer-experience
applies_to:
  package: inkreceipts
  version: 0.5.x
profile: delegated-authority-underwriting/0.1
last_verified_commit: working-tree
last_verified_date: 2026-07-12
related_tests:
  - tests/test_documentation.py
  - tests/test_generated_artifacts.py
  - tests/test_examples.py
related_examples:
  - examples/00_five_minute_proof
related_specs:
  - docs/rely-on-it/conformance.md
  - docs/reference/versions.md
---
# CI and Regression Evidence

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: Developer Experience  
Last verified: `2026-07-12` / `working-tree`

## Capability
This page keeps examples, generated outputs, and canonical docs synchronized through executable checks.

## Trust context
CI can prove drift detection and regression coverage. It does not prove that every external integrator adopts the same controls.

## Prerequisites
Required:
- Python `3.11+`
- Node `22`
- npm

## Minimal path
```bash
python scripts/check_repository.py
```

## Expected artifact
Documentation, examples, and generated reference outputs fail fast when they drift from the current working tree.

## Verify
```bash
python scripts/check_docs.py
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
The canonical docs pass metadata and section checks and the generated artifact set matches the current CLI and API surfaces.

## Failure demonstration
If a page drops front matter, a generated artifact is stale, or an example stops matching the docs, the checks fail.

## What this establishes
- The repo carries executable evidence for its public docs surface.
- Drift between docs and generated outputs is detectable.

## What this does not establish
- That the Node/npm toolchain is present in every environment.
- That passing CI proves production trust or adoption.

## Production considerations
Keep Python, docs, site, and TypeScript verification explicit. The repo-wide script is the fast gate, but generated artifacts and release claims still need review.

## Related specifications
- [Conformance](../rely-on-it/conformance.md)
- [Versions](../reference/versions.md)

## Integrity metadata
- Documentation checks: `tests/test_documentation.py`
- Artifact drift checks: `tests/test_generated_artifacts.py`
