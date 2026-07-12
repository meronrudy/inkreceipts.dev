import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";

import { z } from "zod";
import YAML from "yaml";

import {
  listBuildGuides,
  listCapabilities,
  listDecisions,
  listProducts,
  listProveGuides,
  listQuestions,
  listReferencePages,
  listReleases,
  listSecurityPages,
  listSpecifications,
  type ParsedDocument,
  withoutIndex
} from "@/lib/content";
import type {
  CapabilityFrontmatter,
  DecisionFrontmatter,
  GuideFrontmatter,
  ProductFrontmatter,
  QuestionFrontmatter,
  ReferenceFrontmatter,
  ReleaseFrontmatter,
  SecurityFrontmatter,
  SpecificationFrontmatter
} from "@/lib/content/schema";
import { getRuntimeArtifacts } from "@/lib/site/generated";
import { getVersionMatrixReference } from "@/lib/site/reference";

const ROOT = process.cwd();
const DECISION_MIGRATION_MANIFEST = "data/decision-migration.yaml";
const LEGACY_DECISIONS_DIRECTORY = "docs/decisions";
const ACTIVATION_EVIDENCE_DIRECTORY = "evidence/activation";
const INITIAL_CAPABILITY_IDS = Array.from({ length: 10 }, (_, index) => `IR-CAP-${String(index + 1).padStart(3, "0")}`);

const activationRunSchema = z.object({
  schema_version: z.string(),
  run_id: z.string().min(1),
  evaluator: z.object({
    anonymous_id: z.string().min(1),
    prior_inkreceipts_experience: z.string().min(1),
    python_experience: z.object({
      level: z.string().min(1)
    }),
    domain_experience: z.object({
      underwriting: z.boolean(),
      cryptography: z.boolean()
    })
  }),
  environment: z.object({
    operating_system: z.string(),
    architecture: z.string(),
    python_version: z.string(),
    shell: z.string(),
    package_installer: z.string()
  }),
  timing: z.object({
    start_time_utc: z.string(),
    end_time_utc: z.string(),
    elapsed_seconds: z.number().int().min(0),
    active_seconds: z.number().int().min(0)
  }),
  steps: z.object({
    cloned_repository: z.object({ completed: z.boolean(), timestamp: z.string() }),
    created_environment: z.object({ completed: z.boolean(), timestamp: z.string() }),
    installed_package: z.object({ completed: z.boolean(), timestamp: z.string() }),
    issued_receipt: z.object({ completed: z.boolean(), timestamp: z.string() }),
    verified_receipt: z.object({ completed: z.boolean(), timestamp: z.string() }),
    tampered_receipt: z.object({ completed: z.boolean(), timestamp: z.string() }),
    observed_verification_failure: z.object({ completed: z.boolean(), timestamp: z.string() })
  }),
  assistance: z.object({
    required: z.boolean(),
    interventions: z.array(z.string())
  }),
  undocumented_requirements: z.array(z.string()),
  failure_points: z.array(z.string()),
  result: z.object({
    completed: z.boolean(),
    unaided: z.boolean(),
    under_thirty_minutes: z.boolean(),
    outcome: z.enum(["pending", "pass", "fail"])
  })
});

const activationSummarySchema = z.object({
  schema_version: z.string(),
  protocol: z.string(),
  total_runs: z.number().int().min(0),
  successful_unfamiliar_evaluators: z.number().int().min(0),
  failed_runs_retained: z.number().int().min(0),
  median_elapsed_seconds: z.number().int().min(0),
  maximum_elapsed_seconds: z.number().int().min(0),
  maintainer_interventions: z.number().int().min(0),
  open_blocking_failures: z.number().int().min(0),
  capability: z.literal("IR-CAP-008"),
  recommended_status: z.enum(["ready", "verified"])
});

const decisionMigrationManifestSchema = z.object({
  legacy_records: z.array(
    z.object({
      legacy_path: z.string(),
      canonical_id: z.string().regex(/^DR-\d{4}$/),
      note: z.string().optional()
    })
  )
});

type AnyDocument =
  | ParsedDocument<GuideFrontmatter>
  | ParsedDocument<SpecificationFrontmatter>
  | ParsedDocument<ReferenceFrontmatter>
  | ParsedDocument<SecurityFrontmatter>
  | ParsedDocument<CapabilityFrontmatter>
  | ParsedDocument<DecisionFrontmatter>
  | ParsedDocument<QuestionFrontmatter>
  | ParsedDocument<ReleaseFrontmatter>
  | ParsedDocument<ProductFrontmatter>;

export type ValidationIssue = {
  level: "error" | "warning";
  message: string;
};

export type DerivedSiteData = {
  siteState: {
    current_sdk: string;
    documentation_status: string;
    repository_commit: string;
    schema_version: string;
    last_site_verification: string;
    current_state: {
      sdk_release: string;
      verified_capabilities: number;
      capabilities_ready_to_build: number;
      capabilities_in_implementation: number;
      capabilities_under_assurance: number;
      blocking_questions: number;
      published_test_vectors: number;
      independent_verifiers: number;
    };
    evidence_health: Array<{
      label: string;
      current: number;
      total: number;
      state: string;
      detail: string;
    }>;
  };
  buildNext: Array<{
    capability: string;
    title: string;
    reason: string;
    dependencies: string[];
    evidence_gap: string;
    status: string;
    href: string;
    unblocks: string[];
  }>;
  dependencyGraph: {
    nodes: Array<{
      id: string;
      title: string;
      status: string;
      href: string;
    }>;
    edges: Array<{
      from: string;
      to: string;
    }>;
  };
  evidenceRegistry: {
    capabilities: Record<
      string,
      Array<{
        label: string;
        state: string;
        detail: string;
      }>
    >;
  };
};

const PROHIBITED_PATTERNS = [
  /\benterprise-grade trust\b/i,
  /\bmilitary-grade encryption\b/i,
  /\btamper-proof\b/i,
  /\bverified identity\b/i,
  /\bauthentic and unaltered\b/i
];

function stripCodeFences(body: string) {
  return body.split("```").filter((_, index) => index % 2 === 0).join("");
}

function repoPathExists(relativePath: string): boolean {
  return fs.existsSync(path.join(ROOT, relativePath));
}

function getShortCommit(): string {
  try {
    return execSync("git rev-parse --short HEAD", { cwd: ROOT, encoding: "utf8" }).trim();
  } catch {
    return "working-tree";
  }
}

function readYamlFile<T>(relativePath: string, schema: z.ZodSchema<T>): T | null {
  const absolutePath = path.join(ROOT, relativePath);
  if (!fs.existsSync(absolutePath)) {
    return null;
  }
  const raw = fs.readFileSync(absolutePath, "utf8");
  return schema.parse(YAML.parse(raw));
}

function decisionNumber(id: string): number {
  return Number.parseInt(id.replace("DR-", ""), 10);
}

function listLegacyDecisionPaths(): string[] {
  const absoluteDirectory = path.join(ROOT, LEGACY_DECISIONS_DIRECTORY);
  if (!fs.existsSync(absoluteDirectory)) {
    return [];
  }
  return fs
    .readdirSync(absoluteDirectory)
    .filter((entry) => /^\d{4}-.*\.md$/.test(entry))
    .map((entry) => path.join(LEGACY_DECISIONS_DIRECTORY, entry))
    .sort();
}

function countFiles(directory: string): number {
    const absolutePath = path.join(ROOT, directory);
    if (!fs.existsSync(absolutePath)) {
        return 0;
    }
    let total = 0
    for (const entry of fs.readdirSync(absolutePath, { withFileTypes: true })) {
        if (entry.isFile()) {
            total += 1
            continue
        }
        if (entry.isDirectory()) {
            total += countFiles(path.join(directory, entry.name))
        }
    }
    return total;
}

function countVerifierPackages(): number {
  const absoluteDirectory = path.join(ROOT, "packages");
  if (!fs.existsSync(absoluteDirectory)) {
    return 0;
  }
  return fs
    .readdirSync(absoluteDirectory, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .filter((entry) => entry.name.startsWith("verifier-"))
    .filter((entry) => countFiles(path.join("packages", entry.name)) > 0).length;
}

function listAllDocuments(): AnyDocument[] {
  return [
    ...listProveGuides(),
    ...listBuildGuides(),
    ...listSpecifications(),
    ...listSecurityPages(),
    ...listReferencePages(),
    ...listCapabilities(),
    ...listDecisions(),
    ...listQuestions(),
    ...listReleases(),
    ...listProducts()
  ];
}

function unique<T>(values: T[]): T[] {
  return [...new Set(values)];
}

function loadActivationRuns(): Array<z.infer<typeof activationRunSchema>> {
  const absoluteDirectory = path.join(ROOT, ACTIVATION_EVIDENCE_DIRECTORY);
  if (!fs.existsSync(absoluteDirectory)) {
    return [];
  }
  return fs
    .readdirSync(absoluteDirectory)
    .filter((entry) => /^run-\d{3}\.ya?ml$/.test(entry))
    .sort()
    .map((entry) =>
      activationRunSchema.parse(
        YAML.parse(fs.readFileSync(path.join(absoluteDirectory, entry), "utf8"))
      )
    );
}

function loadActivationSummary(): z.infer<typeof activationSummarySchema> | null {
  const absolutePath = path.join(ROOT, ACTIVATION_EVIDENCE_DIRECTORY, "summary.json");
  if (!fs.existsSync(absolutePath)) {
    return null;
  }
  return activationSummarySchema.parse(JSON.parse(fs.readFileSync(absolutePath, "utf8")));
}

function evidenceStateForPaths(paths: string[]): { current: number; total: number; state: string } {
  if (paths.length === 0) {
    return { current: 0, total: 0, state: "missing" };
  }

  let current = 0;

  for (const relativePath of paths) {
    const absolutePath = path.join(ROOT, relativePath);
    if (!fs.existsSync(absolutePath)) {
      continue;
    }
    current += 1;
  }

  if (current === paths.length) {
    return { current, total: paths.length, state: "current" };
  }
  if (current === 0) {
    return { current, total: paths.length, state: "missing" };
  }
  return { current, total: paths.length, state: "stale" };
}

function computeCapabilityEvidence(
  capability: ParsedDocument<CapabilityFrontmatter>
): Array<{ label: string; state: string; detail: string }> {
  const tests = evidenceStateForPaths(capability.frontmatter.evidence.tests);
  const examples = evidenceStateForPaths(capability.frontmatter.evidence.examples);
  const specifications = evidenceStateForPaths(capability.frontmatter.evidence.specifications);
  const artifacts = evidenceStateForPaths(capability.frontmatter.evidence.artifacts);
  const vectors = evidenceStateForPaths(capability.frontmatter.evidence.vectors);

  return [
    {
      label: "Contract",
      state: "complete",
      detail: `${capability.frontmatter.public_contract.version_impact}`
    },
    {
      label: "Schema",
      state: capability.frontmatter.public_contract.schema.length > 0 ? "complete" : "not-required",
      detail:
        capability.frontmatter.public_contract.schema.length > 0
          ? capability.frontmatter.public_contract.schema.join("; ")
          : "No standalone schema update required."
    },
    {
      label: "Positive tests",
      state: tests.state,
      detail: `${tests.current}/${tests.total} linked test paths current`
    },
    {
      label: "Examples",
      state: examples.state,
      detail: `${examples.current}/${examples.total} linked examples current`
    },
    {
      label: "Specifications",
      state: specifications.state,
      detail: `${specifications.current}/${specifications.total} linked specifications current`
    },
    {
      label: "Artifacts",
      state: artifacts.total > 0 ? artifacts.state : "not-required",
      detail: artifacts.total > 0 ? `${artifacts.current}/${artifacts.total} linked artifact paths current` : "No extra artifact bundle required."
    },
    {
      label: "Vectors",
      state: vectors.total > 0 ? vectors.state : "not-required",
      detail: vectors.total > 0 ? `${vectors.current}/${vectors.total} linked vectors current` : "No vectors required."
    },
    {
      label: "External validation",
      state: capability.frontmatter.evidence.external.length > 0 ? "current" : "not-required",
      detail:
        capability.frontmatter.evidence.external.length > 0
          ? `${capability.frontmatter.evidence.external.length} external evidence links`
          : "Not required for this capability."
    }
  ];
}

function capabilityStatusWeight(status: CapabilityFrontmatter["status"]): number {
  switch (status) {
    case "ready":
      return 5;
    case "approved":
      return 4;
    case "specifying":
      return 3;
    case "proposed":
      return 2;
    case "observed":
      return 1;
    default:
      return 0;
  }
}

function questionIsBlocking(question: ParsedDocument<QuestionFrontmatter>): boolean {
  return question.frontmatter.status !== "resolved" && question.frontmatter.status !== "deferred";
}

function capabilityCanBeReady(
  capability: ParsedDocument<CapabilityFrontmatter>,
  capabilityMap: Map<string, ParsedDocument<CapabilityFrontmatter>>,
  questionMap: Map<string, ParsedDocument<QuestionFrontmatter>>
): boolean {
  const dependencyOk = capability.frontmatter.dependencies.requires.every((dependencyId) => {
    const dependency = capabilityMap.get(dependencyId);
    return dependency && ["verified", "released"].includes(dependency.frontmatter.status);
  });

  const openQuestionOk = capability.frontmatter.open_questions.every((questionId) => {
    const question = questionMap.get(questionId);
    return !question || !questionIsBlocking(question);
  });

  return dependencyOk && openQuestionOk;
}

function calculateBuildNext(
  capabilities: ParsedDocument<CapabilityFrontmatter>[],
  capabilityMap: Map<string, ParsedDocument<CapabilityFrontmatter>>,
  questionMap: Map<string, ParsedDocument<QuestionFrontmatter>>
) {
  return capabilities
    .filter((capability) => capability.frontmatter.build_next)
    .filter((capability) => ["ready", "approved", "specifying"].includes(capability.frontmatter.status))
    .filter((capability) => capabilityCanBeReady(capability, capabilityMap, questionMap))
    .sort((left, right) => {
      const weightDelta = capabilityStatusWeight(right.frontmatter.status) - capabilityStatusWeight(left.frontmatter.status);
      if (weightDelta !== 0) {
        return weightDelta;
      }

      const unblockDelta =
        right.frontmatter.dependencies.blocks.length - left.frontmatter.dependencies.blocks.length;
      if (unblockDelta !== 0) {
        return unblockDelta;
      }

      return left.frontmatter.id.localeCompare(right.frontmatter.id);
    })
    .map((capability) => ({
      capability: capability.frontmatter.id,
      title: capability.frontmatter.title,
      reason: capability.frontmatter.build_next?.reason ?? "Eligible for implementation.",
      dependencies: capability.frontmatter.dependencies.requires,
      evidence_gap: capability.frontmatter.build_next?.evidence_gap ?? "none",
      status: capability.frontmatter.status.toUpperCase(),
      href: `/ledger/capabilities/${capability.frontmatter.id}`,
      unblocks: capability.frontmatter.dependencies.blocks
    }));
}

function deriveSiteData(): DerivedSiteData {
  const capabilities = listCapabilities();
  const questions = listQuestions();
  const versionMatrix = getVersionMatrixReference();

  const capabilityMap = new Map(capabilities.map((capability) => [capability.frontmatter.id, capability]));
  const questionMap = new Map(questions.map((question) => [question.frontmatter.id, question]));

  const buildNext = calculateBuildNext(capabilities, capabilityMap, questionMap);
  const runtimeArtifacts = getRuntimeArtifacts();

  const evidenceRegistry = {
    capabilities: Object.fromEntries(
      capabilities.map((capability) => [capability.frontmatter.id, computeCapabilityEvidence(capability)])
    )
  };

  const uniqueExamplePaths = unique(
    capabilities.flatMap((capability) => capability.frontmatter.evidence.examples).filter(Boolean)
  );
  const uniqueTestPaths = unique(
    capabilities.flatMap((capability) => capability.frontmatter.evidence.tests).filter(Boolean)
  );
  const vectorFiles = unique(capabilities.flatMap((capability) => capability.frontmatter.evidence.vectors));
  const currentExamples = uniqueExamplePaths.filter((examplePath) => repoPathExists(examplePath)).length;
  const currentTests = uniqueTestPaths.filter((testPath) => repoPathExists(testPath)).length;

  const siteState = {
    current_sdk: `v${versionMatrix.version}`,
    documentation_status: "Experimental",
    repository_commit: getShortCommit(),
    schema_version: "v0.1",
    last_site_verification: runtimeArtifacts.generated_at || "pending",
    current_state: {
      sdk_release: `v${versionMatrix.version}`,
      verified_capabilities: capabilities.filter((capability) => capability.frontmatter.status === "verified").length,
      capabilities_ready_to_build: capabilities.filter((capability) => capability.frontmatter.status === "ready").length,
      capabilities_in_implementation: capabilities.filter((capability) => capability.frontmatter.status === "building").length,
      capabilities_under_assurance: capabilities.filter((capability) => capability.frontmatter.status === "proving").length,
      blocking_questions: questions.filter(questionIsBlocking).length,
      published_test_vectors: vectorFiles.filter((vectorPath) => repoPathExists(vectorPath)).length,
      independent_verifiers: countVerifierPackages()
    },
    evidence_health: [
      {
        label: "Executable examples",
        current: currentExamples,
        total: uniqueExamplePaths.length,
        state: currentExamples === uniqueExamplePaths.length ? "current" : "stale",
        detail: `${currentExamples} current / ${Math.max(uniqueExamplePaths.length - currentExamples, 0)} stale`
      },
      {
        label: "Public schemas",
        current: [
          "public/generated/receipt-v0.1.json",
          "public/generated/underwriting-profile-v0.1.json",
          "public/generated/ai-risk-profile-v0.1.json"
        ].filter(
          repoPathExists
        ).length,
        total: 3,
        state:
          [
            "public/generated/receipt-v0.1.json",
            "public/generated/underwriting-profile-v0.1.json",
            "public/generated/ai-risk-profile-v0.1.json"
          ].every(
            repoPathExists
          )
            ? "current"
            : "missing",
        detail: "Receipt, underwriting profile, and AI risk profile schemas"
      },
      {
        label: "CLI snapshots",
        current: ["public/generated/cli-help.txt", "public/generated/demo-output.txt", "public/generated/verify-pass.txt", "public/generated/verify-fail.txt"].filter(
          repoPathExists
        ).length,
        total: 4,
        state:
          ["public/generated/cli-help.txt", "public/generated/demo-output.txt", "public/generated/verify-pass.txt", "public/generated/verify-fail.txt"].every(
            repoPathExists
          )
            ? "current"
            : "stale",
        detail: "CLI help, demo, pass, and fail outputs"
      },
      {
        label: "Capability documents",
        current: capabilities.length,
        total: capabilities.length,
        state: "current",
        detail: `${capabilities.length} canonical capability pages`
      },
      {
        label: "Linked negative tests",
        current: currentTests,
        total: uniqueTestPaths.length,
        state: currentTests === uniqueTestPaths.length ? "current" : "stale",
        detail: `${currentTests}/${uniqueTestPaths.length} linked test paths resolve`
      },
      {
        label: "Conformance vectors",
        current: vectorFiles.filter((vectorPath) => repoPathExists(vectorPath)).length,
        total: vectorFiles.length,
        state: vectorFiles.length > 0 ? "current" : "missing",
        detail: vectorFiles.length > 0 ? `${vectorFiles.length} vector files linked` : "Not yet published"
      },
      {
        label: "External evidence",
        current: capabilities.flatMap((capability) => capability.frontmatter.evidence.external).length,
        total: capabilities.length,
        state: capabilities.some((capability) => capability.frontmatter.evidence.external.length > 0)
          ? "current"
          : "missing",
        detail: capabilities.some((capability) => capability.frontmatter.evidence.external.length > 0)
          ? "External validation linked"
          : "Not yet established"
      }
    ]
  };

  const dependencyGraph = {
    nodes: capabilities.map((capability) => ({
      id: capability.frontmatter.id,
      title: capability.frontmatter.title,
      status: capability.frontmatter.status.toUpperCase(),
      href: `/ledger/capabilities/${capability.frontmatter.id}`
    })),
    edges: capabilities.flatMap((capability) =>
      capability.frontmatter.dependencies.requires.map((dependencyId) => ({
        from: dependencyId,
        to: capability.frontmatter.id
      }))
    )
  };

  return {
    siteState,
    buildNext,
    dependencyGraph,
    evidenceRegistry
  };
}

export function validateSiteContent(): { issues: ValidationIssue[]; derived: DerivedSiteData } {
  const issues: ValidationIssue[] = [];
  const documents = listAllDocuments();
  const capabilities = listCapabilities();
  const decisions = listDecisions();
  const questions = listQuestions();
  const releases = listReleases();
  const referencePages = listReferencePages();

  const seenIds = new Map<string, string>();
  const seenSlugs = new Map<string, string>();
  const capabilityMap = new Map(capabilities.map((capability) => [capability.frontmatter.id, capability]));
  const decisionMap = new Map(decisions.map((decision) => [decision.frontmatter.id, decision]));
  const questionMap = new Map(questions.map((question) => [question.frontmatter.id, question]));

  for (const document of documents) {
    const visibleBody = stripCodeFences(document.body);
    for (const pattern of PROHIBITED_PATTERNS) {
      if (pattern.test(visibleBody)) {
        issues.push({
          level: "error",
          message: `${document.relativePath}: prohibited phrase matched ${pattern}`
        });
      }
    }

    if ("slug" in document.frontmatter) {
      const scopeKey =
        "section" in document.frontmatter
          ? `${document.frontmatter.document_type}:${document.frontmatter.section}:${document.frontmatter.slug}`
          : `${document.frontmatter.document_type}:${document.frontmatter.slug}`;
      if (seenSlugs.has(scopeKey)) {
        issues.push({
          level: "error",
          message: `${document.relativePath}: duplicate slug ${document.frontmatter.slug}`
        });
      }
      seenSlugs.set(scopeKey, document.relativePath);
    }

    if ("id" in document.frontmatter) {
      const id = document.frontmatter.id;
      if (seenIds.has(id)) {
        issues.push({
          level: "error",
          message: `${document.relativePath}: duplicate id ${id}`
        });
      }
      seenIds.set(id, document.relativePath);
    }
  }

  for (const guide of [...listProveGuides(), ...listBuildGuides()]) {
    for (const testPath of guide.frontmatter.evidence.tests) {
      if (!repoPathExists(testPath)) {
        issues.push({ level: "error", message: `${guide.relativePath}: missing test path ${testPath}` });
      }
    }
    for (const examplePath of guide.frontmatter.evidence.examples) {
      if (!repoPathExists(examplePath)) {
        issues.push({ level: "error", message: `${guide.relativePath}: missing example path ${examplePath}` });
      }
    }
    for (const specPath of guide.frontmatter.evidence.specifications) {
      if (!repoPathExists(specPath)) {
        issues.push({ level: "error", message: `${guide.relativePath}: missing specification path ${specPath}` });
      }
    }
  }

  for (const specification of listSpecifications()) {
    if (specification.frontmatter.slug !== "index" && !specification.body) {
      issues.push({ level: "error", message: `${specification.relativePath}: specification body is required` });
    }
  }

  for (const securityDocument of listSecurityPages()) {
    if (securityDocument.frontmatter.slug !== "index" && !securityDocument.body) {
      issues.push({ level: "error", message: `${securityDocument.relativePath}: security body is required` });
    }
  }

  for (const reference of referencePages) {
    if (reference.frontmatter.reference_kind === "python") {
      for (const excludedName of reference.frontmatter.excludes) {
        if (!["AWSKMSSigner", "AzureKeyVaultSigner", "GoogleCloudKMSSigner", "PKCS11Signer"].includes(excludedName)) {
          issues.push({
            level: "warning",
            message: `${reference.relativePath}: unexpected public reference exclusion ${excludedName}`
          });
        }
      }
    }
  }

  for (const capability of capabilities) {
    for (const dependencyId of capability.frontmatter.dependencies.requires) {
      if (!capabilityMap.has(dependencyId)) {
        issues.push({
          level: "error",
          message: `${capability.relativePath}: missing required dependency ${dependencyId}`
        });
      }
    }

    for (const decisionId of capability.frontmatter.evidence.decisions) {
      if (!decisionMap.has(decisionId)) {
        issues.push({
          level: "error",
          message: `${capability.relativePath}: missing decision ${decisionId}`
        });
      }
    }

    for (const questionId of capability.frontmatter.evidence.questions) {
      if (!questionMap.has(questionId)) {
        issues.push({
          level: "error",
          message: `${capability.relativePath}: missing question ${questionId}`
        });
      }
    }

    for (const relativePath of [
      ...capability.frontmatter.evidence.tests,
      ...capability.frontmatter.evidence.examples,
      ...capability.frontmatter.evidence.specifications,
      ...capability.frontmatter.evidence.artifacts,
      ...capability.frontmatter.evidence.vectors
    ]) {
      if (!repoPathExists(relativePath)) {
        issues.push({
          level: "error",
          message: `${capability.relativePath}: missing evidence path ${relativePath}`
        });
      }
    }

    if (capability.frontmatter.status === "ready") {
      if (!capabilityCanBeReady(capability, capabilityMap, questionMap)) {
        issues.push({
          level: "error",
          message: `${capability.relativePath}: ready capability has unmet dependencies or unresolved blocking questions`
        });
      }
    }

    if (capability.frontmatter.status === "verified") {
      const evidenceItems = computeCapabilityEvidence(capability);
      if (evidenceItems.some((item) => item.state === "missing" || item.state === "stale")) {
        issues.push({
          level: "error",
          message: `${capability.relativePath}: verified capability has incomplete evidence`
        });
      }
    }
  }

  for (const decision of decisions) {
    for (const capabilityId of decision.frontmatter.affects) {
      if (!capabilityMap.has(capabilityId)) {
        issues.push({
          level: "error",
          message: `${decision.relativePath}: affects references missing capability ${capabilityId}`
        });
      }
    }
  }

  for (const question of questions) {
    for (const capabilityId of question.frontmatter.affects) {
      if (!capabilityMap.has(capabilityId)) {
        issues.push({
          level: "error",
          message: `${question.relativePath}: affects references missing capability ${capabilityId}`
        });
      }
    }
    for (const dependencyMarker of question.frontmatter.decision_required_before) {
      const [capabilityId] = dependencyMarker.split(":");
      if (!capabilityMap.has(capabilityId)) {
        issues.push({
          level: "error",
          message: `${question.relativePath}: decision_required_before references missing capability ${dependencyMarker}`
        });
      }
    }
  }

  try {
    const manifest = readYamlFile(DECISION_MIGRATION_MANIFEST, decisionMigrationManifestSchema);
    if (!manifest) {
      issues.push({ level: "error", message: `${DECISION_MIGRATION_MANIFEST}: decision migration manifest is required` });
    } else {
      const legacyPaths = listLegacyDecisionPaths();
      const manifestByPath = new Map(manifest.legacy_records.map((record) => [record.legacy_path, record]));

      for (const legacyPath of legacyPaths) {
        const record = manifestByPath.get(legacyPath);
        if (!record) {
          issues.push({
            level: "error",
            message: `${DECISION_MIGRATION_MANIFEST}: missing legacy decision mapping for ${legacyPath}`
          });
          continue;
        }
        const canonicalDecision = decisionMap.get(record.canonical_id);
        if (!canonicalDecision) {
          issues.push({
            level: "error",
            message: `${DECISION_MIGRATION_MANIFEST}: ${legacyPath} maps to missing canonical decision ${record.canonical_id}`
          });
          continue;
        }
        if (canonicalDecision.frontmatter.status === "reserved" && !record.note) {
          issues.push({
            level: "error",
            message: `${DECISION_MIGRATION_MANIFEST}: reserved mapping for ${legacyPath} requires an explanatory note`
          });
        }
      }

      for (const record of manifest.legacy_records) {
        if (!repoPathExists(record.legacy_path)) {
          issues.push({
            level: "error",
            message: `${DECISION_MIGRATION_MANIFEST}: legacy path does not resolve ${record.legacy_path}`
          });
        }
      }
    }
  } catch (error) {
    issues.push({
      level: "error",
      message: `${DECISION_MIGRATION_MANIFEST}: ${(error as Error).message}`
    });
  }

  const decisionNumbers = decisions.map((decision) => decisionNumber(decision.frontmatter.id)).sort((left, right) => left - right);
  if (decisionNumbers.length > 0) {
    for (let expected = decisionNumbers[0]; expected <= decisionNumbers[decisionNumbers.length - 1]; expected += 1) {
      const decisionId = `DR-${String(expected).padStart(4, "0")}`;
      if (!decisionMap.has(decisionId)) {
        issues.push({
          level: "error",
          message: `canonical decision gap: missing ${decisionId}; add a decision record or an explicit tombstone`
        });
      }
    }
  }

  try {
    const requiredActivationFiles = [
      `${ACTIVATION_EVIDENCE_DIRECTORY}/protocol.md`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/evaluator-template.yaml`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/observed-failures.yaml`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/remediation-log.md`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/summary.json`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/run-001.yaml`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/run-002.yaml`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/run-003.yaml`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/run-004.yaml`,
      `${ACTIVATION_EVIDENCE_DIRECTORY}/run-005.yaml`
    ];

    for (const relativePath of requiredActivationFiles) {
      if (!repoPathExists(relativePath)) {
        issues.push({ level: "error", message: `${relativePath}: activation evidence file is required` });
      }
    }

    const activationRuns = loadActivationRuns();
    const activationSummary = loadActivationSummary();
    if (!activationSummary) {
      issues.push({ level: "error", message: `${ACTIVATION_EVIDENCE_DIRECTORY}/summary.json: activation summary is required` });
    } else {
      const completedRuns = activationRuns.filter((run) => run.result.completed).length;
      const successfulUnaidedRuns = activationRuns.filter(
        (run) => run.result.outcome === "pass" && run.result.unaided && run.undocumented_requirements.length === 0
      ).length;
      const failedRuns = activationRuns.filter((run) => run.result.outcome === "fail").length;
      const maintainerInterventions = activationRuns.reduce(
        (total, run) => total + run.assistance.interventions.length,
        0
      );
      if (activationSummary.total_runs !== activationRuns.length) {
        issues.push({
          level: "error",
          message: `${ACTIVATION_EVIDENCE_DIRECTORY}/summary.json: total_runs does not match activation run files`
        });
      }
      if (activationSummary.successful_unfamiliar_evaluators !== successfulUnaidedRuns) {
        issues.push({
          level: "error",
          message: `${ACTIVATION_EVIDENCE_DIRECTORY}/summary.json: successful_unfamiliar_evaluators does not match activation run files`
        });
      }
      if (activationSummary.failed_runs_retained !== failedRuns) {
        issues.push({
          level: "error",
          message: `${ACTIVATION_EVIDENCE_DIRECTORY}/summary.json: failed_runs_retained does not match activation run files`
        });
      }
      if (activationSummary.maintainer_interventions !== maintainerInterventions) {
        issues.push({
          level: "error",
          message: `${ACTIVATION_EVIDENCE_DIRECTORY}/summary.json: maintainer_interventions does not match activation run files`
        });
      }
    }

    const activationCapability = capabilityMap.get("IR-CAP-008");
    if (activationCapability?.frontmatter.status === "verified") {
      const activationSummary = loadActivationSummary();
      if (!activationSummary || activationSummary.recommended_status !== "verified") {
        issues.push({
          level: "error",
          message: `${activationCapability.relativePath}: activation capability is verified without verified activation evidence`
        });
      }
    }
  } catch (error) {
    issues.push({
      level: "error",
      message: `${ACTIVATION_EVIDENCE_DIRECTORY}: ${(error as Error).message}`
    });
  }

  if (withoutIndex(listProveGuides()).length !== 5) {
    issues.push({ level: "error", message: "Prove It must contain exactly five detailed subroutes." });
  }
  if (withoutIndex(listBuildGuides()).length !== 12) {
    issues.push({ level: "error", message: "Build With It must contain exactly twelve detailed subroutes." });
  }
  if (withoutIndex(listSpecifications()).length !== 12) {
    issues.push({ level: "error", message: "Rely on It must contain exactly twelve detailed subroutes." });
  }
  if (withoutIndex(referencePages).length !== 8) {
    issues.push({ level: "error", message: "Reference must contain exactly eight detailed subroutes." });
  }
  for (const capabilityId of INITIAL_CAPABILITY_IDS) {
    if (!capabilityMap.has(capabilityId)) {
      issues.push({ level: "error", message: `Missing required initial capability page ${capabilityId}` });
    }
  }
  if (releases.length < 1) {
    issues.push({ level: "error", message: "At least one release document is required." });
  }
  if (listProducts().length !== 2) {
    issues.push({ level: "error", message: "Exactly two deferred product charters are required." });
  }

  return {
    issues,
    derived: deriveSiteData()
  };
}
