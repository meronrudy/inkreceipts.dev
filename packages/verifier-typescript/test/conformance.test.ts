import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  type ChainVectorCase,
  type ConformanceSuite,
  type DisclosureVectorCase,
  type SingleReceiptVectorCase,
  verifyChainCase,
  verifyDisclosureCase,
  verifyVectorCase
} from "../src/index";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("packaged verifier matches the published conformance suite", () => {
  const suitePath = path.join(ROOT, "vectors", "conformance-vectors.json");
  const suite = JSON.parse(fs.readFileSync(suitePath, "utf8")) as ConformanceSuite;

  for (const item of suite.single_receipt_cases as SingleReceiptVectorCase[]) {
    assert.deepEqual(verifyVectorCase(item), item.expected, item.id);
  }
  for (const item of suite.chain_cases as ChainVectorCase[]) {
    assert.deepEqual(verifyChainCase(item), item.expected, item.id);
  }
  for (const item of suite.disclosure_cases as DisclosureVectorCase[]) {
    assert.deepEqual(verifyDisclosureCase(item), item.expected, item.id);
  }
});
