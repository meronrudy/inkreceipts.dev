from __future__ import annotations

from enum import Enum
from typing import Mapping, Tuple


class Institution(str, Enum):
    BANKING = "Banking"
    INSURANCE = "Insurance"
    LEGAL = "Legal"
    TRUST_RUST_KERNEL = "TrustRustKernel"


class Command(str, Enum):
    ASSESS = "Assess"
    BIND = "Bind"
    RELEASE = "Release"

    ALLOCATE = "Allocate"
    COMMIT = "Commit"
    SETTLE = "Settle"

    AUTHORIZE = "Authorize"
    ENCUMBER = "Encumber"
    DISCHARGE = "Discharge"

    ATTEST = "Attest"
    TRANSFER = "Transfer"
    RECONCILE = "Reconcile"

    DEFINE = "Define"
    CONSTRAIN = "Constrain"
    ADJUDICATE = "Adjudicate"

    DECLARE = "Declare"
    EVIDENCE = "Evidence"
    INDEMNIFY = "Indemnify"


class Edge(str, Enum):
    BANKING_INSURANCE = "BankingInsurance"
    BANKING_LEGAL = "BankingLegal"
    INSURANCE_LEGAL = "InsuranceLegal"


class Direction(str, Enum):
    BANKING_TO_INSURANCE = "BankingToInsurance"
    INSURANCE_TO_BANKING = "InsuranceToBanking"
    BANKING_TO_LEGAL = "BankingToLegal"
    LEGAL_TO_BANKING = "LegalToBanking"
    INSURANCE_TO_LEGAL = "InsuranceToLegal"
    LEGAL_TO_INSURANCE = "LegalToInsurance"


class Severity(str, Enum):
    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"


class ArtifactProfile(str, Enum):
    BANKABIL_RECEIPT = "BankabilReceipt"
    INK_RECEIPT = "BankabilReceipt"
    MODEL_RISK_MEMO = "ModelRiskMemo"
    UNDERWRITER_PACKET = "UnderwriterPacket"
    AUDIT_DOSSIER = "AuditDossier"


COMMANDS_BY_DIRECTION: Mapping[Direction, Tuple[Command, ...]] = {
    Direction.INSURANCE_TO_BANKING: (
        Command.ASSESS,
        Command.BIND,
        Command.RELEASE,
    ),
    Direction.BANKING_TO_INSURANCE: (
        Command.ALLOCATE,
        Command.COMMIT,
        Command.SETTLE,
    ),
    Direction.LEGAL_TO_BANKING: (
        Command.AUTHORIZE,
        Command.ENCUMBER,
        Command.DISCHARGE,
    ),
    Direction.BANKING_TO_LEGAL: (
        Command.ATTEST,
        Command.TRANSFER,
        Command.RECONCILE,
    ),
    Direction.LEGAL_TO_INSURANCE: (
        Command.DEFINE,
        Command.CONSTRAIN,
        Command.ADJUDICATE,
    ),
    Direction.INSURANCE_TO_LEGAL: (
        Command.DECLARE,
        Command.EVIDENCE,
        Command.INDEMNIFY,
    ),
}

EDGE_BY_DIRECTION: Mapping[Direction, Edge] = {
    Direction.INSURANCE_TO_BANKING: Edge.BANKING_INSURANCE,
    Direction.BANKING_TO_INSURANCE: Edge.BANKING_INSURANCE,
    Direction.LEGAL_TO_BANKING: Edge.BANKING_LEGAL,
    Direction.BANKING_TO_LEGAL: Edge.BANKING_LEGAL,
    Direction.LEGAL_TO_INSURANCE: Edge.INSURANCE_LEGAL,
    Direction.INSURANCE_TO_LEGAL: Edge.INSURANCE_LEGAL,
}

INSTITUTIONS_BY_DIRECTION: Mapping[Direction, Tuple[Institution, Institution]] = {
    Direction.INSURANCE_TO_BANKING: (Institution.INSURANCE, Institution.BANKING),
    Direction.BANKING_TO_INSURANCE: (Institution.BANKING, Institution.INSURANCE),
    Direction.LEGAL_TO_BANKING: (Institution.LEGAL, Institution.BANKING),
    Direction.BANKING_TO_LEGAL: (Institution.BANKING, Institution.LEGAL),
    Direction.LEGAL_TO_INSURANCE: (Institution.LEGAL, Institution.INSURANCE),
    Direction.INSURANCE_TO_LEGAL: (Institution.INSURANCE, Institution.LEGAL),
}

DEFAULT_INVARIANTS: Mapping[Command, str] = {
    Command.ASSESS: "risk-to-capital communication preserves assessable exposure geometry",
    Command.BIND: "risk-to-capital communication preserves bound exposure geometry",
    Command.RELEASE: "risk-to-capital communication preserves releasable exposure geometry",
    Command.ALLOCATE: "capital-to-risk communication preserves allocable capital geometry",
    Command.COMMIT: "capital-to-risk communication preserves committed capital geometry",
    Command.SETTLE: "capital-to-risk communication preserves settled capital geometry",
    Command.AUTHORIZE: "authority-to-capital communication preserves authorized action geometry",
    Command.ENCUMBER: "authority-to-capital communication preserves obligated capital geometry",
    Command.DISCHARGE: "authority-to-capital communication preserves discharged obligation state",
    Command.ATTEST: "capital-to-authority communication preserves attestable transaction state",
    Command.TRANSFER: "capital-to-authority communication preserves transferable institutional state",
    Command.RECONCILE: "capital-to-authority communication preserves reconciled transaction state",
    Command.DEFINE: "authority-to-risk communication preserves coverage meaning",
    Command.CONSTRAIN: "authority-to-risk communication preserves bounded risk authority",
    Command.ADJUDICATE: "authority-to-risk communication preserves adjudicated institutional status",
    Command.DECLARE: "risk-to-authority communication preserves declared risk state",
    Command.EVIDENCE: "risk-to-authority communication preserves evidentiary meaning",
    Command.INDEMNIFY: "risk-to-authority communication preserves indemnified obligation state",
}

DEFAULT_TITLES: Mapping[Command, str] = {
    Command.ASSESS: "Insurance assesses AI risk for banking capital allocation.",
    Command.BIND: "Insurance binds an AI risk boundary.",
    Command.RELEASE: "Insurance releases an AI risk state.",
    Command.ALLOCATE: "Banking allocates capital after AI risk assessment.",
    Command.COMMIT: "Banking commits capital to an AI-governed transaction.",
    Command.SETTLE: "Banking settles an AI-governed capital event.",
    Command.AUTHORIZE: "Legal authorizes a banking action.",
    Command.ENCUMBER: "Legal encumbers a banking obligation.",
    Command.DISCHARGE: "Legal discharges obligation after settlement.",
    Command.ATTEST: "Banking attests institutional transaction state to legal authority.",
    Command.TRANSFER: "Banking transfers institutional transaction state.",
    Command.RECONCILE: "Banking reconciles capital state with legal authority.",
    Command.DEFINE: "Legal defines AI operating boundary for insurance.",
    Command.CONSTRAIN: "Legal constrains AI behavior inside an institutional boundary.",
    Command.ADJUDICATE: "Legal adjudicates an AI risk event.",
    Command.DECLARE: "Insurance declares AI risk to legal authority.",
    Command.EVIDENCE: "Insurance submits evidence to legal authority.",
    Command.INDEMNIFY: "Insurance indemnifies an adjudicated risk event.",
}

DEFAULT_ACTIONS: Mapping[Command, str] = {
    Command.ASSESS: "assess_ai_risk",
    Command.BIND: "bind_risk_boundary",
    Command.RELEASE: "release_risk_boundary",
    Command.ALLOCATE: "approve_capital_allocation",
    Command.COMMIT: "commit_institutional_capital",
    Command.SETTLE: "settle_ai_governed_transaction",
    Command.AUTHORIZE: "authorize_institutional_action",
    Command.ENCUMBER: "encumber_institutional_obligation",
    Command.DISCHARGE: "discharge_institutional_obligation",
    Command.ATTEST: "attest_transaction_state",
    Command.TRANSFER: "transfer_institutional_state",
    Command.RECONCILE: "reconcile_transaction_state",
    Command.DEFINE: "define_ai_boundary",
    Command.CONSTRAIN: "constrain_ai_behavior",
    Command.ADJUDICATE: "adjudicate_ai_risk",
    Command.DECLARE: "declare_ai_risk",
    Command.EVIDENCE: "preserve_evidence",
    Command.INDEMNIFY: "indemnify_risk_event",
}
