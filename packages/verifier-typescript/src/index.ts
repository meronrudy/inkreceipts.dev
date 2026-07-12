import { createHash, createPublicKey, verify as verifySignature } from "node:crypto";

const ED25519_SPKI_PREFIX = Buffer.from("302a300506032b6570032100", "hex");
const ALLOWED_PARENT_ACTIONS: Record<string, Set<string>> = {
  recommendation: new Set<string>(),
  referral: new Set<string>(["recommendation"]),
  decline: new Set<string>(["recommendation"]),
  override: new Set<string>(["referral"]),
  quote: new Set<string>(["recommendation", "override"]),
  bind: new Set<string>(["quote"]),
  payment_recommendation: new Set<string>(),
  payment: new Set<string>(["payment_recommendation"]),
  dispute: new Set<string>(["payment"])
};
const PROFILE_NAMES = new Set<string>([
  "underwriting-recommendation-v1",
  "underwriting-quote-v1",
  "underwriting-referral-v1",
  "underwriting-override-v1",
  "underwriting-bind-v1",
  "ai-risk-receipt-v0.1"
]);

export type TrustPolicy = "cryptographic-only";

export type ReceiptVerificationResult = {
  structural_validity: string;
  payload_integrity: string;
  signature_validity: string;
  authority_validity: string;
  evidence_completeness: string;
  signer_identity: string;
  institutional_trust: string;
  revocation: string;
  trust_level: string;
  status: string;
  change_paths: string[];
  finding_codes: string[];
  signed_payload_canonical_json: string;
  signed_payload_sha256: string;
};

export type ChainVerificationResult = {
  status: string;
  verified_order: string[];
  finding_codes: string[];
};

export type DisclosureVerificationResult = {
  status: string;
  finding_codes: string[];
};

export type SingleReceiptVectorCase = {
  id: string;
  description: string;
  receipt_json: string;
  expected: ReceiptVerificationResult;
};

export type ChainVectorCase = {
  id: string;
  description: string;
  receipts_json: string[];
  expected: ChainVerificationResult;
};

export type DisclosureVectorCase = {
  id: string;
  description: string;
  original_receipt_json: string;
  disclosed_receipt_json: string;
  manifest_json: string;
  expected: DisclosureVerificationResult;
};

export type ConformanceSuite = {
  artifact_version: string;
  generated_at: string;
  canonicalization: string;
  signature_algorithm: string;
  single_receipt_cases: SingleReceiptVectorCase[];
  chain_cases: ChainVectorCase[];
  disclosure_cases: DisclosureVectorCase[];
};

type ReceiptLike = string | Record<string, unknown>;

function canonicalize(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalize(item)).join(",")}]`;
  }
  const entries = Object.entries(value as Record<string, unknown>).sort(([left], [right]) => left.localeCompare(right));
  return `{${entries.map(([key, item]) => `${JSON.stringify(key)}:${canonicalize(item)}`).join(",")}}`;
}

function payloadDigest(value: unknown): string {
  return createHash("sha256").update(canonicalize(value), "utf8").digest("hex");
}

function compareValues(signed: unknown, observed: unknown, prefix = ""): string[] {
  if (Array.isArray(signed) && Array.isArray(observed)) {
    const size = Math.max(signed.length, observed.length);
    const changes: string[] = [];
    for (let index = 0; index < size; index += 1) {
      changes.push(...compareValues(signed[index], observed[index], `${prefix}[${index}]`));
    }
    return changes;
  }

  if (signed && observed && typeof signed === "object" && typeof observed === "object") {
    const left = signed as Record<string, unknown>;
    const right = observed as Record<string, unknown>;
    const keys = [...new Set([...Object.keys(left), ...Object.keys(right)])].sort();
    const changes: string[] = [];
    for (const key of keys) {
      const path = prefix ? `${prefix}.${key}` : key;
      if (!(key in left) || !(key in right)) {
        changes.push(path);
        continue;
      }
      changes.push(...compareValues(left[key], right[key], path));
    }
    return changes;
  }

  return signed === observed ? [] : [prefix];
}

function signerIdentity(trustLevel: string, organizationId?: string | null): { signerIdentity: string; institutionalTrust: string } {
  if (trustLevel === "unsigned") {
    return { signerIdentity: "NOT_ESTABLISHED", institutionalTrust: "NOT_ESTABLISHED" };
  }
  if (trustLevel === "development") {
    return { signerIdentity: "SELF_ASSERTED", institutionalTrust: "NOT_ESTABLISHED" };
  }
  if (trustLevel === "registered") {
    return organizationId
      ? { signerIdentity: "ORGANIZATION_BOUND", institutionalTrust: "REGISTRY_SUPPORTED" }
      : { signerIdentity: "NOT_ESTABLISHED", institutionalTrust: "REGISTRY_UNCHECKED" };
  }
  if (trustLevel === "managed") {
    return { signerIdentity: "MANAGED", institutionalTrust: "MANAGED_TRUST" };
  }
  return { signerIdentity: "HARDWARE_BOUND", institutionalTrust: "HARDWARE_ATTESTED" };
}

function verifyEd25519(publicKey: string | null | undefined, signature: string | null | undefined, payload: unknown): boolean {
  if (!publicKey || !signature) {
    return false;
  }
  const key = createPublicKey({
    key: Buffer.concat([ED25519_SPKI_PREFIX, Buffer.from(publicKey, "base64")]),
    format: "der",
    type: "spki"
  });
  return verifySignature(null, Buffer.from(canonicalize(payload), "utf8"), key, Buffer.from(signature, "base64"));
}

function normalizeReceipt(receipt: ReceiptLike): Record<string, any> {
  return typeof receipt === "string" ? (JSON.parse(receipt) as Record<string, any>) : (structuredClone(receipt) as Record<string, any>);
}

function receiptPayload(receipt: Record<string, any>): Record<string, unknown> {
  return Object.fromEntries(Object.entries(receipt).filter(([key]) => key !== "integrity"));
}

function matchesProfile(receipt: Record<string, any>, profileName: string): boolean {
  if (!PROFILE_NAMES.has(profileName)) {
    return false;
  }
  if (profileName === "underwriting-recommendation-v1") {
    return receipt.action === "recommendation" && ["quote", "referral", "decline"].includes(receipt.outcome?.decision);
  }
  if (profileName === "underwriting-quote-v1") {
    return receipt.action === "quote" && receipt.outcome?.premium != null && receipt.outcome?.limit != null;
  }
  if (profileName === "underwriting-referral-v1") {
    return receipt.action === "referral" && Boolean(receipt.outcome?.destination);
  }
  if (profileName === "underwriting-override-v1") {
    return receipt.action === "override" && Boolean(receipt.review?.reviewer);
  }
  if (profileName === "underwriting-bind-v1") {
    return receipt.action === "bind" && Array.isArray(receipt.outcome?.subjectivities) && receipt.outcome.subjectivities.length > 0;
  }
  if (profileName === "ai-risk-receipt-v0.1") {
    return Boolean(receipt.exposure) && Boolean(receipt.uncertainty) && Boolean(receipt.dependencies);
  }
  return false;
}

export function verifyReceipt(receipt: ReceiptLike, _options?: { trustPolicy?: TrustPolicy }): ReceiptVerificationResult {
  const parsed = normalizeReceipt(receipt);
  const signedPayload =
    parsed.integrity?.signed_payload ?? receiptPayload(parsed);
  const observedPayload = receiptPayload(parsed);
  const signature = parsed.integrity?.signature as Record<string, any> | undefined;
  const changes = compareValues(signedPayload, observedPayload);
  const identity = signerIdentity(signature?.trust_level ?? "unsigned", signature?.organization_id);
  const expired = typeof signature?.expires_at === "string" && new Date(signature.expires_at).getTime() < Date.now();
  const reviewComplete = ["completed", "not_required", "overridden"].includes(parsed.review?.status ?? "");
  const authorityValidity =
    (parsed.authority?.approval_required || parsed.review?.required) && !reviewComplete ? "WARNING" : "PASS";
  const incompleteEvidence =
    (Array.isArray(parsed.evidence) &&
      parsed.evidence.some(
        (item: Record<string, unknown>) => String(item.completeness ?? "complete").toLowerCase() !== "complete"
      )) ||
    (Array.isArray(parsed.uncertainty?.missing_evidence) && parsed.uncertainty.missing_evidence.length > 0);
  const evidenceCompleteness = incompleteEvidence ? "WARNING" : "PASS";

  const payloadIntegrity =
    parsed.integrity?.payload_sha256 === payloadDigest(signedPayload) && changes.length === 0 ? "PASS" : "FAIL";
  const snapshotSignatureValid = signature ? verifyEd25519(signature?.public_key, signature?.value, signedPayload) : false;
  const observedSignatureValid = signature ? verifyEd25519(signature?.public_key, signature?.value, observedPayload) : false;
  const signatureValidity = !signature
    ? "UNAVAILABLE"
    : snapshotSignatureValid && observedSignatureValid && payloadIntegrity === "PASS"
      ? "PASS"
      : "FAIL";

  const findingCodes = new Set<string>();
  if (changes.length > 0) {
    findingCodes.add("SIGNED_PAYLOAD_MODIFIED");
  }
  if (signatureValidity === "FAIL") {
    findingCodes.add("OBSERVED_SIGNATURE_INVALID");
  }
  if (!signature) {
    findingCodes.add("UNSIGNED_RECEIPT");
  }
  if (expired) {
    findingCodes.add("SIGNER_METADATA_EXPIRED");
  }
  if (authorityValidity === "WARNING") {
    findingCodes.add("AUTHORITY_REVIEW_REQUIRED");
  }
  if (evidenceCompleteness === "WARNING") {
    findingCodes.add("EVIDENCE_INCOMPLETE");
  }
  if (findingCodes.size === 0) {
    findingCodes.add("RECEIPT_VERIFIED");
  }

  const status =
    findingCodes.has("OBSERVED_SIGNATURE_INVALID") || findingCodes.has("SIGNED_PAYLOAD_MODIFIED")
      ? "FAIL"
      : expired || authorityValidity === "WARNING" || evidenceCompleteness === "WARNING" || !signature
        ? "WARNING"
        : "PASS";

  return {
    structural_validity: "PASS",
    payload_integrity: payloadIntegrity,
    signature_validity: signatureValidity,
    authority_validity: authorityValidity,
    evidence_completeness: evidenceCompleteness,
    signer_identity: identity.signerIdentity,
    institutional_trust: identity.institutionalTrust,
    revocation: expired ? "EXPIRED" : signature ? "NOT_CHECKED" : "NOT_APPLICABLE",
    trust_level: signature?.trust_level ?? "unsigned",
    status,
    change_paths: changes,
    finding_codes: [...findingCodes].sort(),
    signed_payload_canonical_json: canonicalize(signedPayload),
    signed_payload_sha256: payloadDigest(signedPayload)
  };
}

export function verifyVectorCase(testCase: SingleReceiptVectorCase): ReceiptVerificationResult {
  return verifyReceipt(testCase.receipt_json);
}

export function verifyReceiptChain(receipts: ReceiptLike[]): ChainVerificationResult {
  const parsedReceipts = receipts.map((receipt) => normalizeReceipt(receipt));
  const receiptReports = parsedReceipts.map((receipt) => verifyReceipt(receipt));
  const receiptMap = new Map(parsedReceipts.map((receipt) => [receipt.receipt_id as string, receipt]));
  const orderMap = new Map(parsedReceipts.map((receipt, index) => [receipt.receipt_id as string, index]));
  const findingCodes = new Set<string>();

  for (const receipt of parsedReceipts) {
    if (!matchesProfile(receipt, receipt.profile)) {
      findingCodes.add("IR-CHAIN-007");
    }

    for (const parent of (receipt.parents ?? []) as Array<Record<string, string>>) {
      const parentReceipt = receiptMap.get(parent.receipt_id);
      if (!parentReceipt) {
        findingCodes.add("IR-CHAIN-001");
        continue;
      }

      if (parent.sha256 !== parentReceipt.integrity?.payload_sha256) {
        findingCodes.add("IR-CHAIN-002");
      }

      if ((orderMap.get(parentReceipt.receipt_id) ?? 0) > (orderMap.get(receipt.receipt_id) ?? 0)) {
        findingCodes.add("IR-CHAIN-004");
      }

      const allowedActions = ALLOWED_PARENT_ACTIONS[receipt.action] ?? new Set<string>();
      if (allowedActions.size > 0 && !allowedActions.has(parentReceipt.action)) {
        findingCodes.add("IR-CHAIN-003");
      }

      const childOrganization = receipt.integrity?.signature?.organization_id;
      const parentOrganization = parentReceipt.integrity?.signature?.organization_id;
      if (childOrganization && parentOrganization && childOrganization !== parentOrganization) {
        findingCodes.add("IR-CHAIN-005");
      }

      if (
        receipt.authority?.principal !== parentReceipt.authority?.principal ||
        receipt.authority?.profile !== parentReceipt.authority?.profile
      ) {
        findingCodes.add("IR-CHAIN-006");
      }
    }
  }

  const status = findingCodes.size > 0 || receiptReports.some((report) => report.status !== "PASS") ? "FAIL" : "PASS";
  return {
    status,
    verified_order: parsedReceipts.map((receipt) => receipt.receipt_id as string),
    finding_codes: [...findingCodes].sort()
  };
}

export function verifyChainCase(testCase: ChainVectorCase): ChainVerificationResult {
  return verifyReceiptChain(testCase.receipts_json);
}

export function verifyDisclosureBinding(input: {
  originalReceipt: ReceiptLike;
  disclosedReceipt: ReceiptLike;
  manifest: string | Record<string, any>;
}): DisclosureVerificationResult {
  const original = normalizeReceipt(input.originalReceipt);
  const disclosed = normalizeReceipt(input.disclosedReceipt);
  const manifest = typeof input.manifest === "string" ? JSON.parse(input.manifest) as Record<string, any> : structuredClone(input.manifest);
  const findingCodes = new Set<string>();

  if (manifest.source_receipt_id !== original.receipt_id) {
    findingCodes.add("IR-DISCLOSE-001");
  }
  if (manifest.source_sha256 !== original.integrity?.payload_sha256) {
    findingCodes.add("IR-DISCLOSE-002");
  }
  if (manifest.derived_receipt_id !== disclosed.receipt_id) {
    findingCodes.add("IR-DISCLOSE-003");
  }
  if (manifest.derived_sha256 !== disclosed.integrity?.payload_sha256) {
    findingCodes.add("IR-DISCLOSE-004");
  }
  if (findingCodes.size === 0) {
    findingCodes.add("DISCLOSURE_BOUND");
  }

  return {
    status: findingCodes.has("DISCLOSURE_BOUND") && findingCodes.size === 1 ? "PASS" : "FAIL",
    finding_codes: [...findingCodes].sort()
  };
}

export function verifyDisclosureCase(testCase: DisclosureVectorCase): DisclosureVerificationResult {
  return verifyDisclosureBinding({
    originalReceipt: testCase.original_receipt_json,
    disclosedReceipt: testCase.disclosed_receipt_json,
    manifest: testCase.manifest_json
  });
}
