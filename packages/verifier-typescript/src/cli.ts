#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";

import { verifyReceipt } from "./index";

function usage(): string {
  return "Usage: inkreceipts-verify <receipt.json>";
}

function main(argv: string[]): number {
  const target = argv[0];
  if (!target) {
    console.error(usage());
    return 1;
  }

  const absolutePath = path.resolve(process.cwd(), target);
  if (!fs.existsSync(absolutePath)) {
    console.error(`Receipt file not found: ${absolutePath}`);
    return 1;
  }

  const raw = fs.readFileSync(absolutePath, "utf8");
  const report = verifyReceipt(raw, { trustPolicy: "cryptographic-only" });
  console.log(JSON.stringify(report, null, 2));
  return report.status === "FAIL" ? 1 : 0;
}

process.exit(main(process.argv.slice(2)));
