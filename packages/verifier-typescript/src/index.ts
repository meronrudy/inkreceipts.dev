import { createHash, createPublicKey, verify as verifySignature } from "node:crypto";
import geographiclibGeodesic from "geographiclib-geodesic";

const { Geodesic } = geographiclibGeodesic;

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
const REQUIRED_RECEIPT_FIELDS = ["action", "actor", "authority", "review", "outcome", "consequence"] as const;
const REVIEW_COMPLETE_STATUSES = new Set<string>(["completed", "not_required", "overridden"]);
const FAIL_FINDING_CODES = new Set<string>([
  "IR-CHAIN-001",
  "IR-CHAIN-002",
  "IR-CHAIN-003",
  "IR-CHAIN-004",
  "IR-CHAIN-005",
  "IR-CHAIN-006",
  "IR-CHAIN-007",
  "IR-DISCLOSE-001",
  "IR-DISCLOSE-002",
  "IR-DISCLOSE-003",
  "IR-DISCLOSE-004",
  "MISSING_CONTROLS",
  "MISSING_EVIDENCE",
  "MISSING_REQUIRED_FIELD",
  "OBSERVED_SIGNATURE_INVALID",
  "PROFILE_MISMATCH",
  "GEO_CALCULATION_INVALID",
  "GEO_INVALID_COORDINATE",
  "GEO_INVALID_DATUM",
  "GEO_UNKNOWN_POINT_REFERENCE",
  "GEO_UNSUPPORTED_CALCULATION_KIND",
  "SIGNATURE_INVALID",
  "SIGNED_PAYLOAD_DIGEST_MISMATCH",
  "SIGNED_PAYLOAD_MODIFIED",
  "UNSUPPORTED_PROFILE"
]);
const WARNING_FINDING_CODES = new Set<string>([
  "AUTHORITY_REVIEW_REQUIRED",
  "EVIDENCE_INCOMPLETE",
  "SIGNER_METADATA_EXPIRED",
  "UNSIGNED_RECEIPT"
]);

export type TrustPolicy = "cryptographic-only";

export type GeospatialPoint = {
  latitude: number;
  longitude: number;
  label?: string | null;
};

export type GeospatialCalculation = {
  calculation_id?: string | null;
  kind: "inverse" | "direct" | "path_length" | "radius_check";
  from_point_id?: string | null;
  to_point_id?: string | null;
  center_point_id?: string | null;
  target_point_id?: string | null;
  destination_point_id?: string | null;
  azimuth_deg?: number | null;
  distance_m?: number | null;
  initial_azimuth_deg?: number | null;
  final_azimuth_deg?: number | null;
  point_ids?: string[] | null;
  segment_distances_m?: number[] | null;
  total_distance_m?: number | null;
  radius_m?: number | null;
  within_radius?: boolean | null;
};

export type GeospatialContext = {
  datum: "WGS84";
  points: Record<string, GeospatialPoint>;
  calculations: GeospatialCalculation[];
};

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

function roundGeo(value: number): number {
  return Number(value.toFixed(6));
}

function requireGeoNumber(value: number | undefined, fieldName: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error(`geodesic result missing ${fieldName}`);
  }
  return value;
}

export function geodesicInverse(
  start: GeospatialPoint,
  end: GeospatialPoint,
  options?: { fromPointId?: string; toPointId?: string; calculationId?: string | null }
): GeospatialCalculation {
  const inverse = Geodesic.WGS84.Inverse(start.latitude, start.longitude, end.latitude, end.longitude);
  return {
    calculation_id: options?.calculationId ?? null,
    kind: "inverse",
    from_point_id: options?.fromPointId ?? "from",
    to_point_id: options?.toPointId ?? "to",
    distance_m: roundGeo(requireGeoNumber(inverse.s12, "s12")),
    initial_azimuth_deg: roundGeo(requireGeoNumber(inverse.azi1, "azi1")),
    final_azimuth_deg: roundGeo(requireGeoNumber(inverse.azi2, "azi2"))
  };
}

export function geodesicDirect(
  start: GeospatialPoint,
  options: {
    azimuthDeg: number;
    distanceM: number;
    fromPointId?: string;
    destinationPointId?: string;
    destinationLabel?: string | null;
    calculationId?: string | null;
  }
): { destinationPoint: GeospatialPoint; calculation: GeospatialCalculation } {
  const direct = Geodesic.WGS84.Direct(start.latitude, start.longitude, options.azimuthDeg, options.distanceM);
  return {
    destinationPoint: {
      latitude: roundGeo(requireGeoNumber(direct.lat2, "lat2")),
      longitude: roundGeo(requireGeoNumber(direct.lon2, "lon2")),
      label: options.destinationLabel ?? null
    },
    calculation: {
      calculation_id: options.calculationId ?? null,
      kind: "direct",
      from_point_id: options.fromPointId ?? "from",
      destination_point_id: options.destinationPointId ?? "destination",
      azimuth_deg: roundGeo(options.azimuthDeg),
      distance_m: roundGeo(options.distanceM)
    }
  };
}

export function geodesicPathLength(
  points: GeospatialPoint[],
  options?: { pointIds?: string[]; calculationId?: string | null }
): GeospatialCalculation {
  if (points.length < 2) {
    throw new Error("at least two points are required for a geodesic path");
  }
  const segmentDistances = [];
  let totalDistance = 0;
  for (let index = 0; index < points.length - 1; index += 1) {
    const left = points[index]!;
    const right = points[index + 1]!;
    const inverse = Geodesic.WGS84.Inverse(left.latitude, left.longitude, right.latitude, right.longitude);
    const distance = roundGeo(requireGeoNumber(inverse.s12, "s12"));
    segmentDistances.push(distance);
    totalDistance += distance;
  }
  return {
    calculation_id: options?.calculationId ?? null,
    kind: "path_length",
    point_ids: options?.pointIds ?? points.map((_point, index) => `point_${index + 1}`),
    segment_distances_m: segmentDistances,
    total_distance_m: roundGeo(totalDistance)
  };
}

export function geodesicRadiusCheck(
  center: GeospatialPoint,
  target: GeospatialPoint,
  options: {
    radiusM: number;
    centerPointId?: string;
    targetPointId?: string;
    calculationId?: string | null;
  }
): GeospatialCalculation {
  const inverse = geodesicInverse(center, target, {
    fromPointId: options.centerPointId ?? "center",
    toPointId: options.targetPointId ?? "target",
    calculationId: options.calculationId ?? null
  });
  return {
    calculation_id: options.calculationId ?? null,
    kind: "radius_check",
    center_point_id: options.centerPointId ?? "center",
    target_point_id: options.targetPointId ?? "target",
    radius_m: roundGeo(options.radiusM),
    distance_m: inverse.distance_m ?? null,
    within_radius: (inverse.distance_m ?? Number.POSITIVE_INFINITY) <= roundGeo(options.radiusM)
  };
}

export function buildGeospatial(input: {
  points: Record<string, GeospatialPoint>;
  calculations: GeospatialCalculation[];
}): GeospatialContext {
  return {
    datum: "WGS84",
    points: structuredClone(input.points),
    calculations: structuredClone(input.calculations)
  };
}

export function underwritingGeospatial(input: {
  insuredLocation: GeospatialPoint;
  hazardLocation: GeospatialPoint;
  authorityCenter?: GeospatialPoint;
  authorityRadiusM?: number;
}): GeospatialContext {
  const points: Record<string, GeospatialPoint> = {
    insured_location: {
      ...input.insuredLocation,
      label: input.insuredLocation.label ?? "Insured location"
    },
    hazard_location: {
      ...input.hazardLocation,
      label: input.hazardLocation.label ?? "Hazard location"
    }
  };
  const calculations: GeospatialCalculation[] = [
    geodesicInverse(points.insured_location, points.hazard_location, {
      fromPointId: "insured_location",
      toPointId: "hazard_location",
      calculationId: "insured_to_hazard"
    })
  ];
  if (input.authorityCenter) {
    points.authority_center = {
      ...input.authorityCenter,
      label: input.authorityCenter.label ?? "Authority center"
    };
    calculations.push(
      geodesicInverse(points.insured_location, points.authority_center, {
        fromPointId: "insured_location",
        toPointId: "authority_center",
        calculationId: "insured_to_authority_center"
      })
    );
    if (typeof input.authorityRadiusM === "number") {
      calculations.push(
        geodesicRadiusCheck(points.authority_center, points.insured_location, {
          radiusM: input.authorityRadiusM,
          centerPointId: "authority_center",
          targetPointId: "insured_location",
          calculationId: "authority_radius_check"
        })
      );
    }
  }
  return buildGeospatial({ points, calculations });
}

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

function missingRequiredFields(receipt: Record<string, any>): string[] {
  return REQUIRED_RECEIPT_FIELDS.filter((field) => receipt[field] == null);
}

function coerceGeoNumber(value: unknown): number | null {
  if (value == null || typeof value === "boolean") {
    return null;
  }
  const number = typeof value === "number" ? value : typeof value === "string" ? Number(value) : NaN;
  return Number.isFinite(number) ? number : null;
}

function validateGeospatial(geospatial: unknown): Set<string> {
  const findingCodes = new Set<string>();
  if (geospatial == null) {
    return findingCodes;
  }
  if (!geospatial || typeof geospatial !== "object" || Array.isArray(geospatial)) {
    findingCodes.add("GEO_CALCULATION_INVALID");
    return findingCodes;
  }
  const payload = geospatial as Record<string, any>;
  if (payload.datum !== "WGS84") {
    findingCodes.add("GEO_INVALID_DATUM");
  }
  const points = payload.points;
  const pointNames = new Set<string>();
  if (!points || typeof points !== "object" || Array.isArray(points)) {
    findingCodes.add("GEO_CALCULATION_INVALID");
  } else {
    for (const [pointId, point] of Object.entries(points as Record<string, unknown>)) {
      pointNames.add(pointId);
      if (!point || typeof point !== "object" || Array.isArray(point)) {
        findingCodes.add("GEO_INVALID_COORDINATE");
        continue;
      }
      const record = point as Record<string, unknown>;
      const latitude = coerceGeoNumber(record.latitude);
      const longitude = coerceGeoNumber(record.longitude);
      if (latitude == null || longitude == null || latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) {
        findingCodes.add("GEO_INVALID_COORDINATE");
      }
    }
  }
  const calculations = payload.calculations;
  if (!Array.isArray(calculations)) {
    findingCodes.add("GEO_CALCULATION_INVALID");
    return findingCodes;
  }
  for (const calculation of calculations) {
    if (!calculation || typeof calculation !== "object" || Array.isArray(calculation)) {
      findingCodes.add("GEO_CALCULATION_INVALID");
      continue;
    }
    const item = calculation as Record<string, unknown>;
    const kind = item.kind;
    if (typeof kind !== "string") {
      findingCodes.add("GEO_UNSUPPORTED_CALCULATION_KIND");
      continue;
    }
    if (!["inverse", "direct", "path_length", "radius_check"].includes(kind)) {
      findingCodes.add("GEO_UNSUPPORTED_CALCULATION_KIND");
      continue;
    }
    if (kind === "inverse") {
      for (const fieldName of ["from_point_id", "to_point_id"] as const) {
        const pointId = item[fieldName];
        if (typeof pointId !== "string" || !pointNames.has(pointId)) {
          findingCodes.add("GEO_UNKNOWN_POINT_REFERENCE");
        }
      }
      for (const fieldName of ["distance_m", "initial_azimuth_deg", "final_azimuth_deg"] as const) {
        if (coerceGeoNumber(item[fieldName]) == null) {
          findingCodes.add("GEO_CALCULATION_INVALID");
        }
      }
    }
    if (kind === "direct") {
      for (const fieldName of ["from_point_id", "destination_point_id"] as const) {
        const pointId = item[fieldName];
        if (typeof pointId !== "string" || !pointNames.has(pointId)) {
          findingCodes.add("GEO_UNKNOWN_POINT_REFERENCE");
        }
      }
      if (coerceGeoNumber(item.azimuth_deg) == null) {
        findingCodes.add("GEO_CALCULATION_INVALID");
      }
      const distance = coerceGeoNumber(item.distance_m);
      if (distance == null || distance <= 0) {
        findingCodes.add("GEO_CALCULATION_INVALID");
      }
    }
    if (kind === "path_length") {
      const pointIds = item.point_ids;
      const segmentDistances = item.segment_distances_m;
      const totalDistance = coerceGeoNumber(item.total_distance_m);
      if (!Array.isArray(pointIds) || pointIds.length < 2 || pointIds.some((pointId) => typeof pointId !== "string")) {
        findingCodes.add("GEO_CALCULATION_INVALID");
      } else {
        for (const pointId of pointIds) {
          if (!pointNames.has(pointId as string)) {
            findingCodes.add("GEO_UNKNOWN_POINT_REFERENCE");
          }
        }
      }
      if (
        !Array.isArray(segmentDistances) ||
        segmentDistances.some((distance) => {
          const value = coerceGeoNumber(distance);
          return value == null || value <= 0;
        })
      ) {
        findingCodes.add("GEO_CALCULATION_INVALID");
      } else if (Array.isArray(pointIds) && segmentDistances.length !== pointIds.length - 1) {
        findingCodes.add("GEO_CALCULATION_INVALID");
      }
      if (totalDistance == null || totalDistance <= 0) {
        findingCodes.add("GEO_CALCULATION_INVALID");
      }
    }
    if (kind === "radius_check") {
      for (const fieldName of ["center_point_id", "target_point_id"] as const) {
        const pointId = item[fieldName];
        if (typeof pointId !== "string" || !pointNames.has(pointId)) {
          findingCodes.add("GEO_UNKNOWN_POINT_REFERENCE");
        }
      }
      for (const fieldName of ["radius_m", "distance_m"] as const) {
        const value = coerceGeoNumber(item[fieldName]);
        if (value == null || value <= 0) {
          findingCodes.add("GEO_CALCULATION_INVALID");
        }
      }
      if (typeof item.within_radius !== "boolean") {
        findingCodes.add("GEO_CALCULATION_INVALID");
      }
    }
  }
  return findingCodes;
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
  const signedPayload = parsed.integrity?.signed_payload ?? receiptPayload(parsed);
  const observedPayload = receiptPayload(parsed);
  const signature = parsed.integrity?.signature as Record<string, any> | undefined;
  const changes = compareValues(signedPayload, observedPayload);
  const identity = signerIdentity(signature?.trust_level ?? "unsigned", signature?.organization_id);
  const expired = typeof signature?.expires_at === "string" && new Date(signature.expires_at).getTime() < Date.now();
  const reviewComplete = REVIEW_COMPLETE_STATUSES.has(parsed.review?.status ?? "");
  let structuralValidity = "PASS";
  let authorityValidity = "PASS";
  let evidenceCompleteness = "PASS";
  let payloadIntegrity = "PASS";
  let signatureValidity = "UNAVAILABLE";
  const findingCodes = new Set<string>();
  const missingFields = missingRequiredFields(parsed);

  if (missingFields.length > 0) {
    structuralValidity = "FAIL";
    findingCodes.add("MISSING_REQUIRED_FIELD");
  }
  if (!Array.isArray(parsed.evidence) || parsed.evidence.length === 0) {
    structuralValidity = "FAIL";
    findingCodes.add("MISSING_EVIDENCE");
  }
  if (!Array.isArray(parsed.controls) || parsed.controls.length === 0) {
    structuralValidity = "FAIL";
    findingCodes.add("MISSING_CONTROLS");
  }
  if (!PROFILE_NAMES.has(parsed.profile)) {
    structuralValidity = "FAIL";
    findingCodes.add("UNSUPPORTED_PROFILE");
  } else if (missingFields.length === 0 && !matchesProfile(parsed, parsed.profile)) {
    structuralValidity = "FAIL";
    findingCodes.add("PROFILE_MISMATCH");
  }

  if ((parsed.authority?.approval_required || parsed.review?.required) && !reviewComplete) {
    authorityValidity = "WARNING";
    findingCodes.add("AUTHORITY_REVIEW_REQUIRED");
  }
  const incompleteEvidence =
    (Array.isArray(parsed.evidence) &&
      parsed.evidence.some(
        (item: Record<string, unknown>) => String(item.completeness ?? "complete").toLowerCase() !== "complete"
      )) ||
    (Array.isArray(parsed.uncertainty?.missing_evidence) && parsed.uncertainty.missing_evidence.length > 0);
  if (incompleteEvidence) {
    evidenceCompleteness = "WARNING";
    findingCodes.add("EVIDENCE_INCOMPLETE");
  }
  const geospatialFindingCodes = validateGeospatial(parsed.geospatial);
  if (geospatialFindingCodes.size > 0) {
    structuralValidity = "FAIL";
    for (const code of geospatialFindingCodes) {
      findingCodes.add(code);
    }
  }

  const signedPayloadSha256 = payloadDigest(signedPayload);
  const expectedSignedPayloadSha256 = String(parsed.integrity?.payload_sha256 ?? "");
  if (expectedSignedPayloadSha256 !== signedPayloadSha256) {
    payloadIntegrity = "FAIL";
    findingCodes.add("SIGNED_PAYLOAD_DIGEST_MISMATCH");
  }
  if (changes.length > 0) {
    payloadIntegrity = "FAIL";
    findingCodes.add("SIGNED_PAYLOAD_MODIFIED");
  }
  if (!signature) {
    if (!parsed.integrity?.payload_sha256) {
      payloadIntegrity = "UNAVAILABLE";
    }
    findingCodes.add("UNSIGNED_RECEIPT");
  } else {
    let snapshotSignatureValid = false;
    let observedSignatureValid = false;
    let snapshotSignatureError = false;
    try {
      snapshotSignatureValid = verifyEd25519(signature.public_key, signature.value, signedPayload);
    } catch {
      snapshotSignatureError = true;
    }
    try {
      observedSignatureValid = verifyEd25519(signature.public_key, signature.value, observedPayload);
    } catch {
      observedSignatureValid = false;
    }
    if (snapshotSignatureError) {
      findingCodes.add("SIGNATURE_INVALID");
    }
    signatureValidity =
      snapshotSignatureValid && observedSignatureValid && payloadIntegrity === "PASS"
        ? "PASS"
        : "FAIL";
    if (signatureValidity === "FAIL") {
      findingCodes.add("OBSERVED_SIGNATURE_INVALID");
    }
    if (expired) {
      findingCodes.add("SIGNER_METADATA_EXPIRED");
    }
  }
  if (findingCodes.size === 0) {
    findingCodes.add("RECEIPT_VERIFIED");
  }

  const hasFailure = [...findingCodes].some((code) => FAIL_FINDING_CODES.has(code));
  const hasWarning = [...findingCodes].some((code) => WARNING_FINDING_CODES.has(code));
  const status = hasFailure
    ? "FAIL"
    : hasWarning
      ? "WARNING"
      : signatureValidity === "UNAVAILABLE" && payloadIntegrity === "UNAVAILABLE"
        ? "UNAVAILABLE"
        : "PASS";

  return {
    structural_validity: structuralValidity,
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
    signed_payload_sha256: expectedSignedPayloadSha256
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
    if (!PROFILE_NAMES.has(receipt.profile)) {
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

      const allowedActions = receipt.action ? (ALLOWED_PARENT_ACTIONS[receipt.action] ?? new Set<string>()) : new Set<string>();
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

  const status =
    findingCodes.size > 0 || receiptReports.some((report) => report.status === "FAIL")
      ? "FAIL"
      : receiptReports.some((report) => report.status === "WARNING")
        ? "WARNING"
        : "PASS";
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
