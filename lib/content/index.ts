import fs from "node:fs";
import path from "node:path";

import matter from "gray-matter";
import { z, type ZodTypeAny } from "zod";

import {
  capabilityFrontmatterSchema,
  decisionFrontmatterSchema,
  guideFrontmatterSchema,
  productFrontmatterSchema,
  questionFrontmatterSchema,
  referenceFrontmatterSchema,
  releaseFrontmatterSchema,
  securityFrontmatterSchema,
  specificationFrontmatterSchema,
  type CapabilityFrontmatter,
  type DecisionFrontmatter,
  type GuideFrontmatter,
  type ProductFrontmatter,
  type QuestionFrontmatter,
  type ReferenceFrontmatter,
  type ReleaseFrontmatter,
  type SecurityFrontmatter,
  type SpecificationFrontmatter
} from "@/lib/content/schema";

const ROOT = process.cwd();

type ParsedDocument<T> = {
  body: string;
  frontmatter: T;
  relativePath: string;
};

type CollectionName =
  | "prove"
  | "build"
  | "specifications"
  | "reference"
  | "security"
  | "capabilities"
  | "decisions"
  | "questions"
  | "releases"
  | "products";

const COLLECTION_PATHS: Record<CollectionName, string> = {
  prove: "content/guides/prove",
  build: "content/guides/build",
  specifications: "content/specifications",
  reference: "content/reference",
  security: "content/security",
  capabilities: "content/capabilities",
  decisions: "content/decisions",
  questions: "content/questions",
  releases: "content/releases",
  products: "content/products"
};

function listMdxFiles(directory: string): string[] {
  const absoluteDirectory = path.join(ROOT, directory);
  if (!fs.existsSync(absoluteDirectory)) {
    return [];
  }

  return fs
    .readdirSync(absoluteDirectory)
    .filter((fileName) => fileName.endsWith(".mdx"))
    .map((fileName) => path.join(directory, fileName))
    .sort();
}

function parseDocument<S extends ZodTypeAny>(relativePath: string, schema: S): ParsedDocument<z.output<S>> {
  const absolutePath = path.join(ROOT, relativePath);
  const raw = fs.readFileSync(absolutePath, "utf8");
  const { data, content } = matter(raw);
  const frontmatter = schema.parse(data);
  return { body: content.trim(), frontmatter, relativePath };
}

function parseCollection<S extends ZodTypeAny>(collection: CollectionName, schema: S): ParsedDocument<z.output<S>>[] {
  return listMdxFiles(COLLECTION_PATHS[collection]).map((relativePath) => parseDocument(relativePath, schema));
}

function findBySlug<T extends { slug: string }>(documents: ParsedDocument<T>[], slug: string): ParsedDocument<T> | undefined {
  return documents.find((document) => document.frontmatter.slug === slug);
}

function findById<T extends { id: string }>(documents: ParsedDocument<T>[], id: string): ParsedDocument<T> | undefined {
  return documents.find((document) => document.frontmatter.id === id);
}

export function listProveGuides(): ParsedDocument<GuideFrontmatter>[] {
  return parseCollection("prove", guideFrontmatterSchema);
}

export function listBuildGuides(): ParsedDocument<GuideFrontmatter>[] {
  return parseCollection("build", guideFrontmatterSchema);
}

export function listSpecifications(): ParsedDocument<SpecificationFrontmatter>[] {
  return parseCollection("specifications", specificationFrontmatterSchema);
}

export function listReferencePages(): ParsedDocument<ReferenceFrontmatter>[] {
  return parseCollection("reference", referenceFrontmatterSchema);
}

export function listSecurityPages(): ParsedDocument<SecurityFrontmatter>[] {
  return parseCollection("security", securityFrontmatterSchema);
}

export function listCapabilities(): ParsedDocument<CapabilityFrontmatter>[] {
  return parseCollection("capabilities", capabilityFrontmatterSchema);
}

export function listDecisions(): ParsedDocument<DecisionFrontmatter>[] {
  return parseCollection("decisions", decisionFrontmatterSchema);
}

export function listQuestions(): ParsedDocument<QuestionFrontmatter>[] {
  return parseCollection("questions", questionFrontmatterSchema);
}

export function listReleases(): ParsedDocument<ReleaseFrontmatter>[] {
  return parseCollection("releases", releaseFrontmatterSchema);
}

export function listProducts(): ParsedDocument<ProductFrontmatter>[] {
  return parseCollection("products", productFrontmatterSchema);
}

export function getProveGuide(slug: string): ParsedDocument<GuideFrontmatter> | undefined {
  return findBySlug(listProveGuides(), slug);
}

export function getBuildGuide(slug: string): ParsedDocument<GuideFrontmatter> | undefined {
  return findBySlug(listBuildGuides(), slug);
}

export function getSpecification(slug: string): ParsedDocument<SpecificationFrontmatter> | undefined {
  return findBySlug(listSpecifications(), slug);
}

export function getReferencePage(slug: string): ParsedDocument<ReferenceFrontmatter> | undefined {
  return findBySlug(listReferencePages(), slug);
}

export function getSecurityPage(slug: string): ParsedDocument<SecurityFrontmatter> | undefined {
  return findBySlug(listSecurityPages(), slug);
}

export function getCapability(id: string): ParsedDocument<CapabilityFrontmatter> | undefined {
  return findById(listCapabilities(), id);
}

export function getDecision(id: string): ParsedDocument<DecisionFrontmatter> | undefined {
  return findById(listDecisions(), id);
}

export function getQuestion(id: string): ParsedDocument<QuestionFrontmatter> | undefined {
  return findById(listQuestions(), id);
}

export function getRelease(slug: string): ParsedDocument<ReleaseFrontmatter> | undefined {
  return findBySlug(listReleases(), slug);
}

export function getCollectionIndex(
  collection: "prove" | "build" | "specifications" | "reference" | "security"
): ParsedDocument<GuideFrontmatter | SpecificationFrontmatter | ReferenceFrontmatter | SecurityFrontmatter> | undefined {
  if (collection === "prove") {
    return getProveGuide("index");
  }
  if (collection === "build") {
    return getBuildGuide("index");
  }
  if (collection === "specifications") {
    return getSpecification("index");
  }
  if (collection === "reference") {
    return getReferencePage("index");
  }
  return getSecurityPage("index");
}

export function withoutIndex<T extends { slug: string }>(documents: ParsedDocument<T>[]): ParsedDocument<T>[] {
  return documents.filter((document) => document.frontmatter.slug !== "index");
}

export type { ParsedDocument };
