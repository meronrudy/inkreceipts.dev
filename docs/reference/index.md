---
title: Reference
document_type: reference
status: VERIFIED
owner: sdk-core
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
  - docs/rely-on-it/index.md
---
# Reference

Status: VERIFIED  
Applies to: `inkreceipts 0.5.x`  
Profile: `delegated-authority-underwriting/0.1`  
Owner: SDK Core  
Last verified: `2026-07-12` / `working-tree`

## Capability
This section is the exact lookup surface for exported interfaces, generated schemas, fields, enums, findings, exit codes, and version artifacts.

## Trust context
Reference pages describe exact surfaces. They do not replace the normative behavior documents in `docs/rely-on-it/`.

## Prerequisites
Required:
- the generated artifact set for the current working tree

## Minimal path
- [Python API](python.md)
- [CLI](cli.md)
- [Schema](schema.md)
- [Fields](fields.md)
- [Enums](enums.md)
- [Errors](errors.md)
- [Exit codes](exit-codes.md)
- [Geospatial](geospatial.md)
- [Versions](versions.md)

## Expected artifact
The reference surface matches generated artifacts and current code rather than hand-maintained snapshots.

## Verify
```bash
python scripts/generate_docs_artifacts.py --check
```

## Expected verification
Generated inventories stay synchronized with the current package, CLI, schemas, optional geospatial surface, and examples.

## Failure demonstration
If a public symbol, enum, schema field, or CLI help surface changes without regenerating the artifacts, the reference is stale.

## What this establishes
- Which exact surfaces are public today.
- Which generated outputs are safe to use for automation and review.

## What this does not establish
- Future compatibility beyond the documented line.
- Behavior guarantees without the normative protocol pages.

## Production considerations
Use reference pages with the protocol documents together. The reference alone is not a complete semantic contract.

## Related specifications
- [Rely on It](../rely-on-it/index.md)
- [Finding codes](../rely-on-it/finding-codes.md)

## Integrity metadata
- Generated sources: `docs/generated/`, `public/generated/`, `data/generated/`
