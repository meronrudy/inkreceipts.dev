from __future__ import annotations

from typing import Sequence

from .issuance import Banking, Insurance, Legal
from .metadata import ACTIVATION_EVENT
from .models import AuthorityBoundary, Consequence, ControlResult, DemoResult, EvidenceReference, HolonomyLoop, HumanReview, InkReceipt
from .utils import _sha256_hex, _stable_json_bytes
from .verification import verify_receipt


class _StableRng:
    def __init__(self, seed: int = 42):
        self.state = seed & 0xFFFFFFFF

    def next(self) -> int:
        self.state = (1664525 * self.state + 1013904223) & 0xFFFFFFFF
        return self.state

    def choose(self, values: Sequence[str]) -> str:
        return values[self.next() % len(values)]


def _evidence_hash(*parts: str) -> str:
    return _sha256_hex(_stable_json_bytes(parts))


def _loan_receipt(seed: int = 42) -> InkReceipt:
    rng = _StableRng(seed)
    applicant = rng.choose(["oak supply llc", "harbor toolworks", "summit freight partners"])
    model = rng.choose(["credit-risk-copilot", "loan-underwriter", "capital-allocation-agent"])
    amount = [85000.0, 125000.0, 210000.0][rng.next() % 3]
    evidence_hash = _evidence_hash("loan_decision", applicant, model, str(amount), str(seed))

    return Banking.allocate(
        receipt_id="Receipt_demo_loan_000001",
        title="Approve working-capital loan recommendation.",
        action="approve_working_capital_recommendation",
        event=(
            f"AI recommended approving a USD {amount:,.0f} working-capital line for {applicant}, "
            "and the recommendation was promoted for human credit approval."
        ),
        authority=AuthorityBoundary(
            actor=f"{model}@2026.07",
            principal="Senior Credit Officer",
            boundary=(
                "May recommend working-capital facilities up to USD 250000 using retrieved policy "
                "evidence; final approval remains with a named human officer."
            ),
        ),
        evidence=EvidenceReference(
            kind="application_bundle",
            reference=f"evidence://loan_decision/{applicant.replace(' ', '-')}",
            sha256=evidence_hash,
            summary="Borrower financials, model trace, and policy retrieval snapshot.",
        ),
        controls=(
            ControlResult(
                name="policy retrieval",
                result="PASS",
                detail="Required the model to ground the recommendation in credit-policy-7.3.",
            ),
            ControlResult(
                name="model route allowlist",
                result="PASS",
                detail="Verified the request ran on an approved underwriting route.",
            ),
            ControlResult(
                name="amount threshold check",
                result="PASS",
                detail="Confirmed the recommended facility remained below the delegated AI limit.",
            ),
        ),
        review=HumanReview(
            status="approved",
            reviewer="C. Chen, Senior Credit Officer",
            summary="Human reviewer accepted the AI recommendation before any applicant-facing action.",
        ),
        consequence=Consequence(
            summary=f"Recommended issuance of a USD {amount:,.0f} working-capital line.",
            amount=amount,
            currency="USD",
        ),
        evidence_hash=evidence_hash,
        model_id=model,
        model_version=f"{model}@2026.07",
        policy_version="credit-policy-7.3",
        route_id="loan_decision",
    )


def _copilot_receipt(seed: int = 42) -> InkReceipt:
    rng = _StableRng(seed)
    model = rng.choose(["policy-assistant", "employee-copilot", "ops-answer-agent"])
    evidence_hash = _evidence_hash("copilot", model, str(seed))
    return Banking.reconcile(
        receipt_id="Receipt_demo_copilot_000001",
        title="Approve policy answer for employee copilot.",
        action="approve_policy_answer",
        event="AI drafted an employee policy answer grounded in the approved handbook corpus.",
        authority=AuthorityBoundary(
            actor=f"{model}@2026.07",
            principal="People Operations",
            boundary="May answer handbook questions only from approved policy sources and must defer unresolved cases to HR.",
        ),
        evidence=EvidenceReference(
            kind="policy_snapshot",
            reference="evidence://copilot/hr-policy-answer",
            sha256=evidence_hash,
            summary="Retrieved handbook sections and citation trace.",
        ),
        controls=(
            ControlResult(name="citation grounding", result="PASS", detail="Every answer sentence maps to a retrieved policy citation."),
            ControlResult(name="PII redaction", result="PASS", detail="No employee-specific personal data was included in the response."),
        ),
        review=HumanReview(status="not_required", reviewer="", summary="Policy answer stayed within the self-serve approval threshold."),
        consequence=Consequence(summary="Published a compliant internal answer without opening an HR ticket.", amount=0.0, currency="USD"),
        evidence_hash=evidence_hash,
        model_id=model,
        model_version=f"{model}@2026.07",
        policy_version="people-policy-4.1",
        route_id="ai_copilot_answer",
    )


def _claim_receipt(seed: int = 42) -> InkReceipt:
    rng = _StableRng(seed)
    model = rng.choose(["claim-triage", "loss-estimator", "coverage-router"])
    evidence_hash = _evidence_hash("claim", model, str(seed))
    return Insurance.bind(
        receipt_id="Receipt_demo_claim_000001",
        title="Bind AI-assisted claim triage outcome.",
        action="bind_claim_triage_outcome",
        event="AI triaged a property claim into the expedited review queue.",
        authority=AuthorityBoundary(
            actor=f"{model}@2026.07",
            principal="Claims Operations",
            boundary="May route low-severity claims into expedited review; coverage determination remains with a licensed adjuster.",
        ),
        evidence=EvidenceReference(
            kind="claim_packet",
            reference="evidence://claims/expedited-triage-demo",
            sha256=evidence_hash,
            summary="FNOL packet, image set, and estimator trace.",
        ),
        controls=(
            ControlResult(name="coverage boundary check", result="PASS", detail="Confirmed the claim fell within the expedited triage rules."),
            ControlResult(name="severity cap", result="PASS", detail="Estimated loss remained below the auto-routing threshold."),
        ),
        review=HumanReview(status="required", reviewer="Licensed Adjuster", summary="A licensed adjuster must confirm coverage before payout."),
        consequence=Consequence(summary="Moved the claim into the expedited handling lane.", amount=1800.0, currency="USD"),
        evidence_hash=evidence_hash,
        model_id=model,
        model_version=f"{model}@2026.07",
        policy_version="claims-policy-2.9",
        route_id="insurance_claim",
    )


def _notice_receipt(seed: int = 42) -> InkReceipt:
    rng = _StableRng(seed)
    model = rng.choose(["notice-generator", "adverse-action-drafter", "disclosure-router"])
    evidence_hash = _evidence_hash("notice", model, str(seed))
    return Legal.authorize(
        receipt_id="Receipt_demo_notice_000001",
        title="Authorize adverse-action notice draft.",
        action="authorize_notice_generation",
        event="AI drafted an adverse-action notice from verified transaction facts.",
        authority=AuthorityBoundary(
            actor=f"{model}@2026.07",
            principal="Regulatory Counsel",
            boundary="May draft required notices from attested facts only; counsel remains responsible for dispatch approval.",
        ),
        evidence=EvidenceReference(
            kind="transaction_record",
            reference="evidence://notices/adverse-action-demo",
            sha256=evidence_hash,
            summary="Attested transaction state and notice rule lookup.",
        ),
        controls=(
            ControlResult(name="required fields check", result="PASS", detail="Confirmed all mandatory notice fields were populated."),
            ControlResult(name="counsel approval gate", result="PASS", detail="Notice cannot be sent without counsel review."),
        ),
        review=HumanReview(status="approved", reviewer="Regulatory Counsel", summary="Counsel approved the generated notice draft."),
        consequence=Consequence(summary="Prepared a compliant notice for dispatch.", amount=0.0, currency="USD"),
        evidence_hash=evidence_hash,
        model_id=model,
        model_version=f"{model}@2026.07",
        policy_version="notice-policy-1.6",
        route_id="legal_notice",
    )


def _vendor_route_receipt(seed: int = 42) -> InkReceipt:
    rng = _StableRng(seed)
    model = rng.choose(["vendor-route-a", "vendor-route-b", "vendor-route-c"])
    evidence_hash = _evidence_hash("vendor-route", model, str(seed))
    return Banking.attest(
        receipt_id="Receipt_demo_vendor_000001",
        title="Attest approved vendor model route.",
        action="attest_vendor_model_route",
        event="AI request was routed through an approved vendor model boundary.",
        authority=AuthorityBoundary(
            actor=f"{model}@2026.07",
            principal="Model Risk Committee",
            boundary="May serve only the allowlisted use case family and must preserve route evidence for review.",
        ),
        evidence=EvidenceReference(
            kind="route_manifest",
            reference="evidence://vendors/approved-route-demo",
            sha256=evidence_hash,
            summary="Vendor route manifest, approval record, and model inventory snapshot.",
        ),
        controls=(
            ControlResult(name="vendor allowlist", result="PASS", detail="Route appears in the approved vendor inventory."),
            ControlResult(name="use-case restriction", result="PASS", detail="Invocation mapped to an approved workflow category."),
        ),
        review=HumanReview(status="approved", reviewer="Model Risk Analyst", summary="Analyst approved the vendor route for this invocation class."),
        consequence=Consequence(summary="Allowed the request to proceed through the approved vendor route.", amount=0.0, currency="USD"),
        evidence_hash=evidence_hash,
        model_id=model,
        model_version=f"{model}@2026.07",
        policy_version="model-risk-policy-5.2",
        route_id="vendor_model_route",
    )


def mock_receipt(name: str = "loan_decision", seed: int = 42) -> InkReceipt:
    normalized = name.replace("-", "_")
    builders = {
        "loan_decision": _loan_receipt,
        "ai_copilot_answer": _copilot_receipt,
        "insurance_claim": _claim_receipt,
        "legal_notice": _notice_receipt,
        "vendor_model_route": _vendor_route_receipt,
    }
    if normalized not in builders:
        raise ValueError(
            "unknown mock receipt. Allowed: loan_decision, ai_copilot_answer, insurance_claim, legal_notice, vendor_model_route"
        )
    return builders[normalized](seed)


class mock:
    """Deterministic mock workflows."""

    @staticmethod
    def loan_decision(seed: int = 42) -> HolonomyLoop:
        primary = _loan_receipt(seed)
        model_version = primary.model_version

        r1 = Insurance.assess(
            receipt_id="Receipt_loan_000001",
            action="assess_borrower_risk",
            event="Insurance assessed borrower exposure before any capital recommendation.",
            model_version=model_version,
            route_id="loan_decision",
        )
        r2 = primary
        r3 = Legal.define(
            receipt_id="Receipt_loan_000003",
            action="define_approval_boundary",
            event="Legal defined the approval boundary for the AI-assisted loan workflow.",
            model_version=model_version,
            route_id="loan_decision",
        )
        r4 = Insurance.evidence(
            receipt_id="Receipt_loan_000004",
            action="preserve_underwriting_evidence",
            event="Insurance preserved the underwriting trace used for review.",
            model_version=model_version,
            route_id="loan_decision",
        )
        r5 = Banking.attest(
            receipt_id="Receipt_loan_000005",
            action="attest_transaction_state",
            event="Banking attested the reviewed transaction state to legal authority.",
            model_version=model_version,
            route_id="loan_decision",
        )
        r6 = Legal.discharge(
            receipt_id="Receipt_loan_000006",
            action="discharge_approval_obligation",
            event="Legal discharged the approval obligation after the reviewed recommendation was recorded.",
            model_version=model_version,
            route_id="loan_decision",
        )
        return HolonomyLoop([r1, r2, r3, r4, r5, r6])

    @staticmethod
    def ai_copilot_answer(seed: int = 42) -> HolonomyLoop:
        primary = _copilot_receipt(seed)
        r1 = Legal.constrain(
            receipt_id="Receipt_copilot_000001",
            action="constrain_policy_answer_scope",
            event="Legal constrained the copilot to approved handbook sources only.",
            model_version=primary.model_version,
            route_id="ai_copilot_answer",
        )
        r2 = Insurance.declare(
            receipt_id="Receipt_copilot_000002",
            action="declare_answer_risk",
            event="Insurance declared the residual hallucination risk for the policy answer.",
            model_version=primary.model_version,
            route_id="ai_copilot_answer",
        )
        r3 = primary
        return HolonomyLoop([r1, r2, r3])

    @staticmethod
    def insurance_claim(seed: int = 42) -> HolonomyLoop:
        primary = _claim_receipt(seed)
        r1 = Legal.define(
            receipt_id="Receipt_claim_000001",
            action="define_claim_boundary",
            event="Legal defined the coverage boundary for the claim workflow.",
            model_version=primary.model_version,
            route_id="insurance_claim",
        )
        r2 = primary
        r3 = Insurance.evidence(
            receipt_id="Receipt_claim_000003",
            action="preserve_claim_evidence",
            event="Insurance preserved the claim evidence bundle for later review.",
            model_version=primary.model_version,
            route_id="insurance_claim",
        )
        return HolonomyLoop([r1, r2, r3])

    @staticmethod
    def legal_notice(seed: int = 42) -> HolonomyLoop:
        primary = _notice_receipt(seed)
        r1 = primary
        r2 = Banking.attest(
            receipt_id="Receipt_notice_000002",
            action="attest_notice_facts",
            event="Banking attested the transaction facts included in the notice draft.",
            model_version=primary.model_version,
            route_id="legal_notice",
        )
        r3 = Legal.discharge(
            receipt_id="Receipt_notice_000003",
            action="discharge_notice_obligation",
            event="Legal discharged the notice obligation after dispatch evidence was recorded.",
            model_version=primary.model_version,
            route_id="legal_notice",
        )
        return HolonomyLoop([r1, r2, r3])

    @staticmethod
    def vendor_model_route(seed: int = 42) -> HolonomyLoop:
        primary = _vendor_route_receipt(seed)
        r1 = primary
        r2 = Insurance.assess(
            receipt_id="Receipt_vendor_000002",
            action="assess_vendor_route_risk",
            event="Insurance assessed the vendor route before continued use.",
            model_version=primary.model_version,
            route_id="vendor_model_route",
        )
        r3 = Legal.constrain(
            receipt_id="Receipt_vendor_000003",
            action="constrain_vendor_route",
            event="Legal constrained the vendor route to approved institutional use cases.",
            model_version=primary.model_version,
            route_id="vendor_model_route",
        )
        return HolonomyLoop([r1, r2, r3])


def bankabil_demo(seed: int = 42) -> DemoResult:
    receipt = mock_receipt("loan_decision", seed=seed)
    signature = receipt.sign()
    loop = mock.loan_decision(seed=seed)
    report = verify_receipt(receipt, signature=signature, require_signature=True)
    return DemoResult(
        receipt=receipt,
        signature=signature,
        loop=loop,
        report=report,
        next_step="bankabil replay demo-receipt.json",
        activation_event=ACTIVATION_EVENT,
    )


def demo() -> HolonomyLoop:
    return mock.loan_decision(seed=42)
