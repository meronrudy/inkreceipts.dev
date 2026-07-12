import { createHash, createPublicKey, verify as verifySignature } from "node:crypto";

type VectorCase = {
  id: string;
  description: string;
  receipt_json: string;
  expected: {
    structural_validity: string;
    payload_integrity: string;
    signature_validity: string;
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
};

const ED25519_SPKI_PREFIX = Buffer.from("302a300506032b6570032100", "hex");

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

export function verifyVectorCase(testCase: VectorCase) {
  const parsed = JSON.parse(testCase.receipt_json) as Record<string, any>;
  const signedPayload = parsed.integrity?.signed_payload ?? Object.fromEntries(Object.entries(parsed).filter(([key]) => key !== "integrity"));
  const observedPayload = Object.fromEntries(Object.entries(parsed).filter(([key]) => key !== "integrity"));
  const signature = parsed.integrity?.signature as Record<string, any> | undefined;
  const changes = compareValues(signedPayload, observedPayload);
  const identity = signerIdentity(signature?.trust_level ?? "unsigned", signature?.organization_id);
  const expired =
    typeof signature?.expires_at === "string" && new Date(signature.expires_at).getTime() < Date.now();

  const payloadIntegrity =
    parsed.integrity?.payload_sha256 === payloadDigest(signedPayload) && changes.length === 0 ? "PASS" : "FAIL";
  const snapshotSignatureValid = verifyEd25519(signature?.public_key, signature?.value, signedPayload);
  const observedSignatureValid = verifyEd25519(signature?.public_key, signature?.value, observedPayload);
  const signatureValidity = snapshotSignatureValid && observedSignatureValid && payloadIntegrity === "PASS" ? "PASS" : "FAIL";

  const findingCodes = new Set<string>();
  if (changes.length > 0) {
    findingCodes.add("SIGNED_PAYLOAD_MODIFIED");
  }
  if (signatureValidity === "FAIL") {
    findingCodes.add("OBSERVED_SIGNATURE_INVALID");
  }
  if (expired) {
    findingCodes.add("SIGNER_METADATA_EXPIRED");
  }
  if (findingCodes.size === 0) {
    findingCodes.add("RECEIPT_VERIFIED");
  }

  const status = findingCodes.has("OBSERVED_SIGNATURE_INVALID") || findingCodes.has("SIGNED_PAYLOAD_MODIFIED")
    ? "FAIL"
    : expired
      ? "WARNING"
      : "PASS";

  return {
    structural_validity: "PASS",
    payload_integrity: payloadIntegrity,
    signature_validity: signatureValidity,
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

