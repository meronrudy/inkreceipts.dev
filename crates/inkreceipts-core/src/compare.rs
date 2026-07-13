use crate::error::Result;
use crate::limits::MAX_ACTION_ID_LEN;
use crate::types::{BoundedBytes, Decision, Sha256Digest};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct VerifiedReceiptSummary<'a> {
    pub action_id: &'a [u8],
    pub manifest_hash: Sha256Digest,
    pub policy_hash: Sha256Digest,
    pub model_ref_hash: Sha256Digest,
    pub decision: Decision,
}

impl<'a> VerifiedReceiptSummary<'a> {
    pub fn new(
        action_id: &'a [u8],
        manifest_hash: Sha256Digest,
        policy_hash: Sha256Digest,
        model_ref_hash: Sha256Digest,
        decision: Decision,
    ) -> Result<Self> {
        let summary = Self {
            action_id,
            manifest_hash,
            policy_hash,
            model_ref_hash,
            decision,
        };
        summary.validate()?;
        Ok(summary)
    }

    pub fn validate(&self) -> Result<()> {
        let _ = BoundedBytes::<MAX_ACTION_ID_LEN>::new(self.action_id)?;
        self.manifest_hash
            .validate_non_zero("verified receipt summary manifest_hash must not be zero")?;
        self.policy_hash
            .validate_non_zero("verified receipt summary policy_hash must not be zero")?;
        self.model_ref_hash
            .validate_non_zero("verified receipt summary model_ref_hash must not be zero")?;
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Default)]
pub struct ComparisonOut {
    pub comparable: bool,
    pub same_action: bool,
    pub same_manifest: bool,
    pub same_policy: bool,
    pub same_model: bool,
    pub same_decision: bool,
}

pub fn compare_receipts(
    left: VerifiedReceiptSummary<'_>,
    right: VerifiedReceiptSummary<'_>,
    out: &mut ComparisonOut,
) -> Result<()> {
    left.validate()?;
    right.validate()?;
    out.same_action = left.action_id == right.action_id;
    out.same_manifest = left.manifest_hash == right.manifest_hash;
    out.same_policy = left.policy_hash == right.policy_hash;
    out.same_model = left.model_ref_hash == right.model_ref_hash;
    out.same_decision = left.decision == right.decision;
    out.comparable = out.same_action && out.same_policy && out.same_model;
    Ok(())
}
