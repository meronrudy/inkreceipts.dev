use crate::error::{Error, ErrorKind, Result};
use crate::limits::{
    MAX_ACTION_ID_LEN, MAX_KEY_ID_LEN, MAX_ORG_ID_LEN, MAX_POLICY_ID_LEN, MAX_POLICY_VERSION_LEN,
    MAX_PROFILE_ID_LEN, MAX_REASONS, MAX_REASON_CODE_LEN, MAX_RECEIPT_ID_LEN,
};
use crate::model_waist::{ModelWaist, RuntimeClaim};
use crate::types::{BoundedBytes, Decision, Sha256Digest, TimestampUtc};

pub type ReasonCode<'a> = BoundedBytes<'a, MAX_REASON_CODE_LEN>;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ReceiptSchemaVersion {
    V1,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct IssuerClaim<'a> {
    pub issuer_key_id: BoundedBytes<'a, MAX_KEY_ID_LEN>,
    pub issuer_org_id: Option<BoundedBytes<'a, MAX_ORG_ID_LEN>>,
}

impl<'a> IssuerClaim<'a> {
    pub fn validate(&self) -> Result<()> {
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PolicyBinding<'a> {
    pub policy_id: BoundedBytes<'a, MAX_POLICY_ID_LEN>,
    pub policy_version: BoundedBytes<'a, MAX_POLICY_VERSION_LEN>,
    pub policy_hash: Sha256Digest,
}

impl<'a> PolicyBinding<'a> {
    pub fn validate(&self) -> Result<()> {
        self.policy_hash
            .validate_non_zero("policy binding policy_hash must not be zero")
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ReasonList<'a> {
    pub items: &'a [ReasonCode<'a>],
}

impl<'a> ReasonList<'a> {
    pub fn new(items: &'a [ReasonCode<'a>]) -> Result<Self> {
        let reasons = Self { items };
        reasons.validate()?;
        Ok(reasons)
    }

    pub fn validate(&self) -> Result<()> {
        if self.items.len() > MAX_REASONS {
            return Err(Error::new(
                ErrorKind::Bounds,
                "receipt exceeds maximum reason count",
            ));
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ReceiptPayload<'a> {
    pub schema_version: ReceiptSchemaVersion,
    pub receipt_id: BoundedBytes<'a, MAX_RECEIPT_ID_LEN>,
    pub receipt_profile: BoundedBytes<'a, MAX_PROFILE_ID_LEN>,
    pub action_id: BoundedBytes<'a, MAX_ACTION_ID_LEN>,
    pub issued_at: TimestampUtc,
    pub issuer: IssuerClaim<'a>,
    pub manifest_hash: Sha256Digest,
    pub policy: PolicyBinding<'a>,
    pub runtime: RuntimeClaim,
    pub model: ModelWaist<'a>,
    pub decision: Decision,
    pub reasons: ReasonList<'a>,
    pub evidence_summary_hash: Sha256Digest,
    pub controls_summary_hash: Sha256Digest,
}

impl<'a> ReceiptPayload<'a> {
    pub fn validate(&self) -> Result<()> {
        self.issued_at.validate()?;
        self.issuer.validate()?;
        self.policy.validate()?;
        self.runtime.validate()?;
        self.model.validate()?;
        self.reasons.validate()?;
        if self.runtime != self.model.runtime {
            return Err(Error::new(
                ErrorKind::InvalidValue,
                "receipt runtime must match model.runtime",
            ));
        }
        self.manifest_hash
            .validate_non_zero("receipt manifest_hash must not be zero")?;
        self.evidence_summary_hash
            .validate_non_zero("receipt evidence_summary_hash must not be zero")?;
        self.controls_summary_hash
            .validate_non_zero("receipt controls_summary_hash must not be zero")?;
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ReceiptInput<'a> {
    pub payload: ReceiptPayload<'a>,
}

pub fn build_receipt_payload<'a>(input: ReceiptInput<'a>) -> Result<ReceiptPayload<'a>> {
    input.payload.validate()?;
    Ok(input.payload)
}
