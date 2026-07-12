import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

import {
  type ChainVectorCase,
  type ConformanceSuite,
  type DisclosureVectorCase,
  type SingleReceiptVectorCase,
  verifyChainCase,
  verifyDisclosureCase,
  verifyVectorCase
} from "../../packages/verifier-typescript/src/index";

const ROOT = process.cwd();

test("typescript independent verifier matches published conformance vectors", () => {
  const suitePath = path.join(ROOT, "packages/verifier-typescript/vectors/conformance-vectors.json");
  const suite = JSON.parse(fs.readFileSync(suitePath, "utf8")) as ConformanceSuite;

  assert.equal(Array.isArray(suite.single_receipt_cases), true);
  assert.equal(Array.isArray(suite.chain_cases), true);
  assert.equal(Array.isArray(suite.disclosure_cases), true);
  for (const item of suite.single_receipt_cases as SingleReceiptVectorCase[]) {
    const actual = verifyVectorCase(item);
    assert.deepEqual(actual, item.expected, item.id);
  }
  for (const item of suite.chain_cases as ChainVectorCase[]) {
    const actual = verifyChainCase(item);
    assert.deepEqual(actual, item.expected, item.id);
  }
  for (const item of suite.disclosure_cases as DisclosureVectorCase[]) {
    const actual = verifyDisclosureCase(item);
    assert.deepEqual(actual, item.expected, item.id);
  }
});
