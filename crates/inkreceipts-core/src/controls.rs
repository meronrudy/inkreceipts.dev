use crate::error::{Error, ErrorKind, Result};
use crate::limits::MAX_CONTROLS;
use crate::types::{Sha256Digest, TimestampUtc};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ControlType {
    HumanReview,
    Approval,
    DualControl,
    PolicyException,
    SupervisorOverride,
    ExternalAudit,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ControlStatus {
    Present,
    Approved,
    Rejected,
    Expired,
    Invalid,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ControlObservation {
    pub control_type: ControlType,
    pub action_hash: Sha256Digest,
    pub status: ControlStatus,
    pub actor_hash: Sha256Digest,
    pub observed_at: TimestampUtc,
    pub evidence_hash: Option<Sha256Digest>,
}

impl ControlObservation {
    pub fn validate(&self) -> Result<()> {
        self.observed_at.validate()
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ControlSet<'a> {
    pub observations: &'a [ControlObservation],
}

impl<'a> ControlSet<'a> {
    pub fn validate(&self) -> Result<()> {
        if self.observations.len() > MAX_CONTROLS {
            return Err(Error::new(
                ErrorKind::Bounds,
                "control set exceeds maximum observation count",
            ));
        }
        for observation in self.observations {
            observation.validate()?;
        }
        Ok(())
    }

    pub fn has_present(&self, control_type: ControlType) -> bool {
        self.observations.iter().any(|observation| {
            observation.control_type == control_type
                && matches!(
                    observation.status,
                    ControlStatus::Present | ControlStatus::Approved
                )
        })
    }
}
