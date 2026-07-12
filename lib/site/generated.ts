import fs from "node:fs";
import path from "node:path";

const ROOT = process.cwd();

function readJsonFile<T>(relativePath: string, fallback: T): T {
  const absolutePath = path.join(ROOT, relativePath);
  if (!fs.existsSync(absolutePath)) {
    return fallback;
  }

  return JSON.parse(fs.readFileSync(absolutePath, "utf8")) as T;
}

export type SiteState = {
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

export type BuildNextEntry = {
  capability: string;
  title: string;
  reason: string;
  dependencies: string[];
  evidence_gap: string;
  status: string;
  href: string;
  unblocks: string[];
};

export type DependencyGraphData = {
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

export type EvidenceRegistry = {
  capabilities: Record<
    string,
    Array<{
      label: string;
      state: string;
      detail: string;
    }>
  >;
};

export type RuntimeArtifacts = {
  artifact_version: string;
  generated_at: string;
  checks: Array<{
    code: string;
    status: string;
    message: string;
  }>;
  environment: {
    python_version: string;
    platform: string;
  };
  cli_help: string;
  demo_command: string;
  demo_output: string;
  verify_pass: string;
  verify_fail: string;
  doctor_output: string;
};

export function getSiteState(): SiteState {
  return readJsonFile("data/generated/site-state.json", {
    current_sdk: "v0.x",
    documentation_status: "Experimental",
    repository_commit: "working-tree",
    schema_version: "v0.1",
    last_site_verification: "not-generated",
    current_state: {
      sdk_release: "v0.x",
      verified_capabilities: 0,
      capabilities_ready_to_build: 0,
      capabilities_in_implementation: 0,
      capabilities_under_assurance: 0,
      blocking_questions: 0,
      published_test_vectors: 0,
      independent_verifiers: 0
    },
    evidence_health: []
  });
}

export function getBuildNext(): BuildNextEntry[] {
  return readJsonFile("data/generated/build-next.json", []);
}

export function getDependencyGraph(): DependencyGraphData {
  return readJsonFile("data/generated/dependency-graph.json", { nodes: [], edges: [] });
}

export function getEvidenceRegistry(): EvidenceRegistry {
  return readJsonFile("data/generated/evidence-registry.json", { capabilities: {} });
}

export function getRuntimeArtifacts(): RuntimeArtifacts {
  return readJsonFile("data/generated/runtime-artifacts.json", {
    artifact_version: "1",
    generated_at: "",
    checks: [],
    environment: {
      python_version: "<PYTHON_VERSION>",
      platform: "<PLATFORM>"
    },
    cli_help: "",
    demo_command: "",
    demo_output: "",
    verify_pass: "",
    verify_fail: "",
    doctor_output: ""
  });
}
