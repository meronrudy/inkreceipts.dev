import { validateSiteContent } from "../lib/site/governance";

const { issues } = validateSiteContent();

if (issues.length === 0) {
  console.log("site content validation: PASS");
  process.exit(0);
}

for (const issue of issues) {
  const stream = issue.level === "error" ? console.error : console.warn;
  stream(`${issue.level.toUpperCase()}: ${issue.message}`);
}

process.exit(issues.some((issue) => issue.level === "error") ? 1 : 0);
