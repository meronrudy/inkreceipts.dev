import fs from "node:fs";
import path from "node:path";

const ROOT = process.cwd();

function readJson<T>(relativePath: string, fallback: T): T {
  const absolutePath = path.join(ROOT, relativePath);
  if (!fs.existsSync(absolutePath)) {
    return fallback;
  }
  return JSON.parse(fs.readFileSync(absolutePath, "utf8")) as T;
}

function readText(relativePath: string): string {
  const absolutePath = path.join(ROOT, relativePath);
  if (!fs.existsSync(absolutePath)) {
    return "";
  }
  return fs.readFileSync(absolutePath, "utf8");
}

export function getPythonApiReference() {
  return readJson<{ version: string; exports: string[] }>("data/generated/python-api.json", {
    version: "0.0.0",
    exports: []
  });
}

export function getFindingCodesReference() {
  return readJson<
    Record<
      string,
      {
        category: string;
        default_severity: string;
        normative_meaning: string;
        required_fields: string[];
      }
    >
  >("data/finding-codes.json", {});
}

export function getVersionMatrixReference() {
  return readJson<{
    package: string;
    version: string;
    requires_python: string;
    supported_python: string[];
  }>("data/generated/version-matrix.json", {
    package: "inkreceipts",
    version: "0.0.0",
    requires_python: ">=3.11",
    supported_python: []
  });
}

export function getPublicEnumsReference() {
  return readJson<Record<string, string[]>>("data/generated/public-enums.json", {});
}

export function getReceiptSchemaReference() {
  return readJson<Record<string, unknown>>("public/generated/receipt-v0.1.json", {});
}

export function getUnderwritingProfileSchemaReference() {
  return readJson<Record<string, unknown>>("public/generated/underwriting-profile-v0.1.json", {});
}

export function getAiRiskProfileSchemaReference() {
  return readJson<Record<string, unknown>>("public/generated/ai-risk-profile-v0.1.json", {});
}

export function getCliHelpReference() {
  return readText("public/generated/cli-help.txt");
}

export function schemaFieldRows() {
  const receiptSchema = getReceiptSchemaReference() as {
    required?: string[];
    properties?: Record<string, { title?: string; type?: string | string[] }>;
  };
  const required = new Set(receiptSchema.required ?? []);
  const properties = receiptSchema.properties ?? {};
  return Object.entries(properties).map(([name, schema]) => ({
    name,
    required: required.has(name),
    type: Array.isArray(schema.type) ? schema.type.join(" | ") : schema.type ?? "object",
    title: schema.title ?? name
  }));
}
