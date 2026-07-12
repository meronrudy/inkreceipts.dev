import test from "node:test";
import assert from "node:assert/strict";

import { validateSiteContent } from "../../lib/site/governance";

test("site governance validates canonical information architecture", () => {
  const { derived } = validateSiteContent();

  assert.equal(Array.isArray(derived.buildNext), true);
  assert.equal(Array.isArray(derived.dependencyGraph.nodes), true);
  assert.equal(Array.isArray(derived.siteState.evidence_health), true);
});
