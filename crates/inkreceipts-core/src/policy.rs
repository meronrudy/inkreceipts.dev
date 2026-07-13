use crate::controls::{ControlSet, ControlType};
use crate::error::{Error, ErrorKind, Result};
use crate::limits::{
    MAX_CONDITIONS, MAX_POLICY_ID_LEN, MAX_POLICY_VERSION_LEN, MAX_REASON_CODE_LEN, MAX_RULES,
};
use crate::model_waist::{
    ModelClass, ModelWaist, PluginTrustLevel, ReplayStrength, RuntimeClaim, RuntimeKind,
};
use crate::types::{BoundedBytes, Decision, Sha256Digest};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RuleEffect {
    Pass,
    Warn,
    Fail,
}

impl RuleEffect {
    pub const fn decision(self) -> Decision {
        match self {
            Self::Pass => Decision::Pass,
            Self::Warn => Decision::Warn,
            Self::Fail => Decision::Fail,
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ConditionValue {
    None,
    Bool(bool),
    RuntimeKind(RuntimeKind),
    ReplayStrength(ReplayStrength),
    ModelClass(ModelClass),
    ControlType(ControlType),
    PluginTrustLevel(PluginTrustLevel),
    Digest(Sha256Digest),
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ConditionOp {
    Always,
    RuntimeKindEquals,
    ReplayStrengthAtLeast,
    ModelClassEquals,
    OutputSchemaEquals,
    RequiresHumanReview,
    ControlPresent,
    ControlAbsent,
    ProviderFallbacksAllowed,
    LocalFilesHashed,
    PluginTrustLevelAtLeast,
    And,
    Or,
    Not,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ConditionNode {
    pub op: ConditionOp,
    pub left: Option<u16>,
    pub right: Option<u16>,
    pub value: ConditionValue,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CompiledRule<'a> {
    pub rule_id_hash: Sha256Digest,
    pub priority: u16,
    pub root: u16,
    pub effect: RuleEffect,
    pub reason_code: BoundedBytes<'a, MAX_REASON_CODE_LEN>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CompiledPolicy<'a> {
    pub policy_id: BoundedBytes<'a, MAX_POLICY_ID_LEN>,
    pub policy_version: BoundedBytes<'a, MAX_POLICY_VERSION_LEN>,
    pub policy_hash: Sha256Digest,
    pub rules: &'a [CompiledRule<'a>],
    pub conditions: &'a [ConditionNode],
    pub default_decision: Decision,
}

#[derive(Clone, Copy, Debug)]
pub struct PolicyInput<'a> {
    pub runtime: &'a RuntimeClaim,
    pub model: &'a ModelWaist<'a>,
    pub controls: &'a ControlSet<'a>,
    pub requires_human_review: bool,
}

#[derive(Debug)]
pub struct ReasonWriter<'a> {
    buf: &'a mut [&'a [u8]],
    len: usize,
}

impl<'a> ReasonWriter<'a> {
    pub fn new(buf: &'a mut [&'a [u8]]) -> Self {
        Self { buf, len: 0 }
    }

    pub fn push(&mut self, reason: BoundedBytes<'a, MAX_REASON_CODE_LEN>) -> Result<()> {
        if self.len >= self.buf.len() {
            return Err(Error::new(
                ErrorKind::BufferTooSmall,
                "reason buffer is full",
            ));
        }
        self.buf[self.len] = reason.as_bytes();
        self.len += 1;
        Ok(())
    }

    pub const fn len(&self) -> usize {
        self.len
    }

    pub const fn is_empty(&self) -> bool {
        self.len == 0
    }

    pub fn as_slice(&self) -> &[&'a [u8]] {
        &self.buf[..self.len]
    }
}

#[derive(Debug)]
pub struct EvaluationOut<'a> {
    pub decision: Decision,
    pub reasons: ReasonWriter<'a>,
}

impl<'a> CompiledPolicy<'a> {
    pub fn new(
        policy_id: BoundedBytes<'a, MAX_POLICY_ID_LEN>,
        policy_version: BoundedBytes<'a, MAX_POLICY_VERSION_LEN>,
        policy_hash: Sha256Digest,
        rules: &'a [CompiledRule<'a>],
        conditions: &'a [ConditionNode],
        default_decision: Decision,
    ) -> Result<Self> {
        let policy = Self {
            policy_id,
            policy_version,
            policy_hash,
            rules,
            conditions,
            default_decision,
        };
        policy.validate()?;
        Ok(policy)
    }

    pub fn validate(&self) -> Result<()> {
        if self.rules.len() > MAX_RULES {
            return Err(Error::new(
                ErrorKind::Bounds,
                "policy exceeds maximum rule count",
            ));
        }
        if self.conditions.len() > MAX_CONDITIONS {
            return Err(Error::new(
                ErrorKind::Bounds,
                "policy exceeds maximum condition count",
            ));
        }

        let mut previous_priority = None;
        for rule in self.rules {
            rule.validate(self.conditions.len())?;
            if let Some(previous) = previous_priority {
                if rule.priority < previous {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "compiled policy rules must be sorted by priority",
                    ));
                }
            }
            previous_priority = Some(rule.priority);
        }

        for (index, node) in self.conditions.iter().enumerate() {
            validate_condition_node(self.conditions, index, node)?;
        }

        Ok(())
    }
}

impl<'a> CompiledRule<'a> {
    fn validate(&self, node_count: usize) -> Result<()> {
        if self.root as usize >= node_count {
            return Err(Error::new(
                ErrorKind::RuleIndexOutOfBounds,
                "compiled rule root index is out of bounds",
            ));
        }
        Ok(())
    }
}

impl<'a> PolicyInput<'a> {
    pub fn validate(&self) -> Result<()> {
        self.runtime.validate()?;
        self.model.validate()?;
        self.controls.validate()?;
        if self.model.runtime != *self.runtime {
            return Err(Error::new(
                ErrorKind::InvalidValue,
                "policy input runtime must match model.runtime",
            ));
        }
        Ok(())
    }
}

fn node_at(nodes: &[ConditionNode], index: u16) -> Result<&ConditionNode> {
    nodes.get(index as usize).ok_or(Error::new(
        ErrorKind::RuleIndexOutOfBounds,
        "condition index out of bounds",
    ))
}

fn validate_child_index(
    nodes: &[ConditionNode],
    parent_index: usize,
    child: u16,
    context: &'static str,
) -> Result<()> {
    let child_index = child as usize;
    if child_index >= nodes.len() {
        return Err(Error::new(ErrorKind::RuleIndexOutOfBounds, context));
    }
    if child_index >= parent_index {
        return Err(Error::new(
            ErrorKind::InvalidValue,
            "condition graph children must refer to earlier nodes",
        ));
    }
    Ok(())
}

fn validate_condition_node(
    nodes: &[ConditionNode],
    index: usize,
    node: &ConditionNode,
) -> Result<()> {
    match node.op {
        ConditionOp::Always | ConditionOp::RequiresHumanReview => {
            if !matches!(node.value, ConditionValue::None) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "condition op requires an empty value payload",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::RuntimeKindEquals => {
            if !matches!(node.value, ConditionValue::RuntimeKind(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "runtime_kind_equals requires a runtime kind value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::ReplayStrengthAtLeast => {
            if !matches!(node.value, ConditionValue::ReplayStrength(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "replay_strength_at_least requires a replay strength value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::ModelClassEquals => {
            if !matches!(node.value, ConditionValue::ModelClass(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "model_class_equals requires a model class value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::OutputSchemaEquals => {
            if !matches!(node.value, ConditionValue::Digest(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "output_schema_equals requires a digest value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::ControlPresent | ConditionOp::ControlAbsent => {
            if !matches!(node.value, ConditionValue::ControlType(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "control predicate requires a control type value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::ProviderFallbacksAllowed | ConditionOp::LocalFilesHashed => {
            if !matches!(node.value, ConditionValue::Bool(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "boolean predicate requires a bool value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::PluginTrustLevelAtLeast => {
            if !matches!(node.value, ConditionValue::PluginTrustLevel(_)) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "plugin trust predicate requires a trust level value",
                ));
            }
            if node.left.is_some() || node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "leaf condition nodes must not include child indices",
                ));
            }
        }
        ConditionOp::And | ConditionOp::Or => {
            if !matches!(node.value, ConditionValue::None) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "logical condition nodes must not include a value payload",
                ));
            }
            let left = node.left.ok_or(Error::new(
                ErrorKind::MissingField,
                "logical condition is missing left operand",
            ))?;
            let right = node.right.ok_or(Error::new(
                ErrorKind::MissingField,
                "logical condition is missing right operand",
            ))?;
            validate_child_index(
                nodes,
                index,
                left,
                "logical condition left operand is out of bounds",
            )?;
            validate_child_index(
                nodes,
                index,
                right,
                "logical condition right operand is out of bounds",
            )?;
        }
        ConditionOp::Not => {
            if !matches!(node.value, ConditionValue::None) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "not condition nodes must not include a value payload",
                ));
            }
            let inner = node.left.ok_or(Error::new(
                ErrorKind::MissingField,
                "not condition is missing operand",
            ))?;
            if node.right.is_some() {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "not condition must not include a right operand",
                ));
            }
            validate_child_index(
                nodes,
                index,
                inner,
                "not condition operand is out of bounds",
            )?;
        }
    }
    Ok(())
}

fn eval_node(input: &PolicyInput<'_>, nodes: &[ConditionNode], index: u16) -> Result<bool> {
    let node = node_at(nodes, index)?;
    Ok(match node.op {
        ConditionOp::Always => true,
        ConditionOp::RuntimeKindEquals => {
            matches!(node.value, ConditionValue::RuntimeKind(kind) if input.runtime.runtime_kind == kind)
        }
        ConditionOp::ReplayStrengthAtLeast => {
            matches!(node.value, ConditionValue::ReplayStrength(floor) if input.runtime.replay_strength >= floor)
        }
        ConditionOp::ModelClassEquals => {
            matches!(node.value, ConditionValue::ModelClass(class) if input.model.identity.model_class == class)
        }
        ConditionOp::OutputSchemaEquals => matches!(
            node.value,
            ConditionValue::Digest(digest)
                if input.model.invocation.response_schema_hash == Some(digest)
                    || matches!(input.model.invocation.requested_output, crate::model_waist::RequestedOutput::JsonSchema { schema_hash } if schema_hash == digest)
        ),
        ConditionOp::RequiresHumanReview => input.requires_human_review,
        ConditionOp::ControlPresent => {
            matches!(node.value, ConditionValue::ControlType(control) if input.controls.has_present(control))
        }
        ConditionOp::ControlAbsent => {
            matches!(node.value, ConditionValue::ControlType(control) if !input.controls.has_present(control))
        }
        ConditionOp::ProviderFallbacksAllowed => matches!(
            node.value,
            ConditionValue::Bool(value) if input.runtime.provider_routing.fallbacks_allowed == value
        ),
        ConditionOp::LocalFilesHashed => matches!(
            node.value,
            ConditionValue::Bool(value) if input.model.identity.identity_evidence.local_files_hashed() == value
        ),
        ConditionOp::PluginTrustLevelAtLeast => matches!(
            node.value,
            ConditionValue::PluginTrustLevel(level) if input.model.plugin.trust_level as u8 >= level as u8
        ),
        ConditionOp::And => {
            let left = eval_node(
                input,
                nodes,
                node.left.ok_or(Error::new(
                    ErrorKind::MissingField,
                    "and left operand missing",
                ))?,
            )?;
            let right = eval_node(
                input,
                nodes,
                node.right.ok_or(Error::new(
                    ErrorKind::MissingField,
                    "and right operand missing",
                ))?,
            )?;
            left && right
        }
        ConditionOp::Or => {
            let left = eval_node(
                input,
                nodes,
                node.left.ok_or(Error::new(
                    ErrorKind::MissingField,
                    "or left operand missing",
                ))?,
            )?;
            let right = eval_node(
                input,
                nodes,
                node.right.ok_or(Error::new(
                    ErrorKind::MissingField,
                    "or right operand missing",
                ))?,
            )?;
            left || right
        }
        ConditionOp::Not => !eval_node(
            input,
            nodes,
            node.left
                .ok_or(Error::new(ErrorKind::MissingField, "not operand missing"))?,
        )?,
    })
}

pub fn evaluate_policy<'a>(
    input: PolicyInput<'a>,
    policy: CompiledPolicy<'a>,
    out: &mut EvaluationOut<'a>,
) -> Result<()> {
    input.validate()?;
    policy.validate()?;
    out.decision = policy.default_decision;
    for rule in policy.rules {
        if eval_node(&input, policy.conditions, rule.root)? {
            out.decision = out.decision.combine(rule.effect.decision());
            out.reasons.push(rule.reason_code)?;
        }
    }
    Ok(())
}
