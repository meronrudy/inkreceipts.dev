import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

import { verifyVectorCase } from "../../test_vectors/typescript/verifier";

const ROOT = process.cwd();

test("typescript independent verifier matches published conformance vectors", () => {
  const suitePath = path.join(ROOT, "test_vectors/typescript/conformance-vectors.json");
  const suite = JSON.parse(fs.readFileSync(suitePath, "utf8")) as {
    cases: Array<Parameters<typeof verifyVectorCase>[0]>;
  };

  assert.equal(Array.isArray(suite.cases), true);
  for (const item of suite.cases) {
    const actual = verifyVectorCase(item);
    assert.deepEqual(actual, item.expected, item.id);
  }
});
