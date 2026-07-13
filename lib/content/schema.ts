import { z } from "zod";

const isoDate = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);

export const guideStatusSchema = z.enum(["experimental", "illustrative", "normative", "verified"]);
export const capabilityStatusSchema = z.enum([
  "observed",
  "proposed",
  "specifying",
  "approved",
  "ready",
  "building",
  "proving",
  "verified",
  "released",
  "deprecated"
]);
export const decisionStatusSchema = z.enum(["accepted", "rejected", "deferred", "superseded", "reserved"]);
export const questionStatusSchema = z.enum(["open", "researching", "decision-ready", "resolved", "deferred"]);
export const releaseStatusSchema = z.enum(["planned", "current", "superseded"]);

const buildNextSchema = z.object({
  reason: z.string(),
  evidence_gap: z.string().default("none")
});

const commonDocSchema = z.object({
  title: z.string(),
  slug: z.string(),
  summary: z.string(),
  owner: z.string(),
  updated: isoDate,
  document_type: z.string()
});

export const guideFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("guide"),
  status: guideStatusSchema,
  section: z.enum(["prove", "build"]),
  related_capabilities: z.array(z.string()).default([]),
  evidence: z
    .object({
      tests: z.array(z.string()).default([]),
      examples: z.array(z.string()).default([]),
      specifications: z.array(z.string()).default([])
    })
    .default({ tests: [], examples: [], specifications: [] }),
  claim_boundary: z
    .object({
      proves: z.array(z.string()).default([]),
      does_not_prove: z.array(z.string()).default([])
    })
    .optional()
});

export const specificationFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("specification"),
  status: guideStatusSchema,
  related_capabilities: z.array(z.string()).default([]),
  normative_scope: z.enum(["protocol", "profile", "assurance", "security", "privacy", "compatibility"])
});

export const referenceFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("reference"),
  status: guideStatusSchema,
  reference_kind: z.enum(["python", "cli", "schema", "fields", "enums", "errors", "exit-codes", "versions", "geospatial"]),
  excludes: z.array(z.string()).default([])
});

export const securityFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("security"),
  status: guideStatusSchema,
  security_scope: z.enum(["threat-model", "assurance"])
});

const dependencySchema = z.object({
  requires: z.array(z.string()).default([]),
  blocks: z.array(z.string()).default([])
});

const impactSchema = z.object({
  python_api: z.array(z.string()).default([]),
  cli_behavior: z.array(z.string()).default([]),
  data_model: z.array(z.string()).default([]),
  schema: z.array(z.string()).default([]),
  errors: z.array(z.string()).default([]),
  version_impact: z.string()
});

const claimBoundarySchema = z.object({
  proves: z.array(z.string()),
  does_not_prove: z.array(z.string())
});

const failureSchema = z.object({
  code: z.string(),
  condition: z.string(),
  meaning: z.string()
});

const implementationEnvelopeSchema = z.object({
  executable_loc: z.object({ low: z.number().int(), high: z.number().int() }),
  test_loc: z.object({ low: z.number().int(), high: z.number().int() }),
  fixture_count: z.object({ low: z.number().int(), high: z.number().int() }),
  vector_count: z.object({ low: z.number().int(), high: z.number().int() }),
  specification_sections: z.number().int(),
  independent_implementations_required: z.boolean()
});

const evidenceLinksSchema = z.object({
  tests: z.array(z.string()).default([]),
  examples: z.array(z.string()).default([]),
  specifications: z.array(z.string()).default([]),
  decisions: z.array(z.string()).default([]),
  questions: z.array(z.string()).default([]),
  artifacts: z.array(z.string()).default([]),
  vectors: z.array(z.string()).default([]),
  external: z.array(z.string()).default([])
});

export const capabilityFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("capability"),
  id: z.string().regex(/^IR-CAP-\d{3}$/),
  status: capabilityStatusSchema,
  reviewers: z.array(z.string()).default([]),
  scope: z.enum(["local-sdk", "protocol", "developer-experience", "security"]),
  target_release: z.string(),
  created: isoDate,
  capability_statement: z.string(),
  problem: z.string(),
  user: z.string(),
  trust_impact: z.enum(["material", "moderate", "low"]),
  dependencies: dependencySchema,
  strategic_fit: z.object({
    underwriting_first: z.enum(["strong", "moderate", "weak"]),
    developer_activation: z.enum(["strong", "moderate", "weak"]),
    trust_credibility: z.enum(["strong", "moderate", "weak"]),
    local_sdk_fit: z.enum(["strong", "moderate", "weak"])
  }),
  public_contract: impactSchema,
  public_behavior: z.object({
    added: z.array(z.string()).default([]),
    changed: z.array(z.string()).default([]),
    removed: z.array(z.string()).default([])
  }),
  failure_model: z.array(failureSchema),
  claim_boundary: claimBoundarySchema,
  non_goals: z.array(z.string()).min(1),
  implementation: implementationEnvelopeSchema,
  evidence: evidenceLinksSchema,
  release_gate: z.array(z.string()).min(1),
  open_questions: z.array(z.string()).default([]),
  build_next: buildNextSchema.optional()
});

export const decisionFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("decision"),
  id: z.string().regex(/^DR-\d{4}$/),
  status: decisionStatusSchema,
  date: isoDate,
  owners: z.array(z.string()).min(1),
  reviewers: z.array(z.string()).default([]),
  affects: z.array(z.string()).default([])
});

export const questionFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("question"),
  id: z.string().regex(/^Q-\d{3}$/),
  status: questionStatusSchema,
  owner: z.string(),
  affects: z.array(z.string()).default([]),
  decision_required_before: z.array(z.string()).default([])
});

export const releaseFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("release"),
  id: z.string(),
  status: releaseStatusSchema,
  date: isoDate,
  capabilities: z.array(z.string()).default([])
});

export const productFrontmatterSchema = commonDocSchema.extend({
  document_type: z.literal("product"),
  id: z.string(),
  status: z.literal("deferred-product-charter"),
  authorization_trigger: z.string()
});

export type GuideFrontmatter = z.output<typeof guideFrontmatterSchema>;
export type SpecificationFrontmatter = z.output<typeof specificationFrontmatterSchema>;
export type ReferenceFrontmatter = z.output<typeof referenceFrontmatterSchema>;
export type SecurityFrontmatter = z.output<typeof securityFrontmatterSchema>;
export type CapabilityFrontmatter = z.output<typeof capabilityFrontmatterSchema>;
export type DecisionFrontmatter = z.output<typeof decisionFrontmatterSchema>;
export type QuestionFrontmatter = z.output<typeof questionFrontmatterSchema>;
export type ReleaseFrontmatter = z.output<typeof releaseFrontmatterSchema>;
export type ProductFrontmatter = z.output<typeof productFrontmatterSchema>;
