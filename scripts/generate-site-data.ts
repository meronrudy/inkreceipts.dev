import fs from "node:fs";
import path from "node:path";

import { validateSiteContent } from "../lib/site/governance";

const ROOT = process.cwd();
const CHECK_MODE = process.argv.includes("--check");
const SITE_STATE_PATH = "data/generated/site-state.json";

function renderJson(value: unknown): string {
  return `${JSON.stringify(value, null, 2)}\n`;
}

function normalizeGeneratedContent(relativePath: string, content: string): string {
  if (relativePath !== SITE_STATE_PATH) {
    return content;
  }

  try {
    const parsed = JSON.parse(content) as Record<string, unknown>;
    delete parsed.repository_commit;
    return renderJson(parsed);
  } catch {
    return content;
  }
}

const { issues, derived } = validateSiteContent();
const errors = issues.filter((issue) => issue.level === "error");

if (errors.length > 0) {
  console.error(errors.map((issue) => issue.message).join("\n"));
  process.exit(1);
}

const generatedFiles = {
  "data/generated/site-state.json": renderJson(derived.siteState),
  "data/generated/build-next.json": renderJson(derived.buildNext),
  "data/generated/dependency-graph.json": renderJson(derived.dependencyGraph),
  "data/generated/evidence-registry.json": renderJson(derived.evidenceRegistry)
};

if (CHECK_MODE) {
  const mismatches = Object.entries(generatedFiles).filter(([relativePath, expected]) => {
    const absolutePath = path.join(ROOT, relativePath);
    if (!fs.existsSync(absolutePath)) {
      return true;
    }
    const actual = fs.readFileSync(absolutePath, "utf8");
    return normalizeGeneratedContent(relativePath, actual) !== normalizeGeneratedContent(relativePath, expected);
  });
  if (mismatches.length > 0) {
    for (const [relativePath] of mismatches) {
      console.error(`generated site data drift: ${relativePath}`);
    }
    process.exit(1);
  }
} else {
  for (const [relativePath, content] of Object.entries(generatedFiles)) {
    const absolutePath = path.join(ROOT, relativePath);
    fs.mkdirSync(path.dirname(absolutePath), { recursive: true });
    fs.writeFileSync(absolutePath, content, "utf8");
  }
}

const warnings = issues.filter((issue) => issue.level === "warning");
if (warnings.length > 0) {
  console.warn(warnings.map((issue) => issue.message).join("\n"));
}

console.log(CHECK_MODE ? "site data: PASS" : "site data: updated");
