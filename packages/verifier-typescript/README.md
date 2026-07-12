# `@inkreceipts/verifier-typescript`

Independent TypeScript verifier package for the published Ink Receipts protocol boundary.

Constraints:

- no Python subprocesses
- no shared Python implementation code
- only published schemas, specifications, and vectors as inputs

Commands:

```bash
npm run conformance --workspace @inkreceipts/verifier-typescript
npm exec --workspace @inkreceipts/verifier-typescript inkreceipts-verify receipt.json
```

Programmatic API:

```ts
import { verifyReceipt } from "@inkreceipts/verifier-typescript";

const report = verifyReceipt(receiptJson, {
  trustPolicy: "cryptographic-only"
});
```
