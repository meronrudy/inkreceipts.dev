export type PrimaryNavItem = {
  title: string;
  href: string;
};

export const PRIMARY_NAV: PrimaryNavItem[] = [
  { title: "Prove It", href: "/prove" },
  { title: "Build With It", href: "/build" },
  { title: "Rely on It", href: "/rely" },
  { title: "Build Ledger", href: "/ledger" },
  { title: "Reference", href: "/reference" }
];

export const SECTION_INTROS = {
  prove: {
    title: "Prove It",
    eyebrow: "Experiential paths",
    description: "Issue, verify, inspect, tamper, and watch the exact claim boundary hold."
  },
  build: {
    title: "Build With It",
    eyebrow: "Developer tasks",
    description: "Implementation guides organized around consequential underwriting work."
  },
  rely: {
    title: "Rely on It",
    eyebrow: "Normative material",
    description: "Protocol, trust, compatibility, and assurance constraints for third-party reliance."
  },
  security: {
    title: "Security",
    eyebrow: "Threat boundaries",
    description: "Threat models, verification boundaries, and remaining exposures for consequential receipt use."
  },
  reference: {
    title: "Reference",
    eyebrow: "Exact lookup",
    description: "Schemas, fields, enums, errors, exit codes, and exported interfaces."
  },
  ledger: {
    title: "Build Ledger",
    eyebrow: "Governed product sequencing",
    description: "What has been observed, authorized, blocked, built, proven, and released."
  }
} as const;

export const GITHUB_URL = "https://github.com/meronrudy/inkreceipts.dev";
