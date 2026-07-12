import fs from "node:fs";
import path from "node:path";

import { validateSiteContent } from "../lib/site/governance";

const ROOT = process.cwd();

function writeJson(relativePath: string, value: unknown) {
  const absolutePath = path.join(ROOT, relativePath);
  fs.mkdirSync(path.dirname(absolutePath), { recursive: true });
  fs.writeFileSync(absolutePath, `${JSON.stringify(value, null, 2)}\n`, "utf8");
}

const { issues, derived } = validateSiteContent();
const errors = issues.filter((issue) => issue.level === "error");

if (errors.length > 0) {
  console.error(errors.map((issue) => issue.message).join("\n"));
  process.exit(1);
}

writeJson("data/generated/site-state.json", derived.siteState);
writeJson("data/generated/build-next.json", derived.buildNext);
writeJson("data/generated/dependency-graph.json", derived.dependencyGraph);
writeJson("data/generated/evidence-registry.json", derived.evidenceRegistry);

const warnings = issues.filter((issue) => issue.level === "warning");
if (warnings.length > 0) {
  console.warn(warnings.map((issue) => issue.message).join("\n"));
}

console.log("site data: updated");
