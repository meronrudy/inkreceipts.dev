use crate::error::{Error, ErrorKind, Result};
use crate::limits::{MAX_MODEL_SLUG_LEN, MAX_PLUGIN_ID_HINT_LEN};
use crate::types::{BoundedBytes, Sha256Digest};

fn validate_optional_digest(digest: Option<Sha256Digest>, context: &'static str) -> Result<()> {
    if let Some(digest) = digest {
        digest.validate_non_zero(context)?;
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ModelClass {
    OpenWeight,
    ClosedWeight,
    HostedApi,
    Replay,
    DeterministicDemo,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum IdentityEvidence {
    Declared,
    ProviderDeclared {
        provider_model_id_hash: Sha256Digest,
    },
    LocalFilesHashed {
        weights_hash: Sha256Digest,
        tokenizer_hash: Option<Sha256Digest>,
        config_hash: Option<Sha256Digest>,
    },
    ContainerHashed {
        image_hash: Sha256Digest,
    },
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ModelIdentityClaim<'a> {
    pub model_class: ModelClass,
    pub model_ref_hash: Sha256Digest,
    pub model_slug: BoundedBytes<'a, MAX_MODEL_SLUG_LEN>,
    pub identity_evidence: IdentityEvidence,
}

impl<'a> ModelIdentityClaim<'a> {
    pub fn validate(&self) -> Result<()> {
        self.model_ref_hash
            .validate_non_zero("model identity model_ref_hash must not be zero")?;

        match self.model_class {
            ModelClass::DeterministicDemo | ModelClass::Replay => {
                if !matches!(self.identity_evidence, IdentityEvidence::Declared) {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "deterministic_demo and replay model classes require declared identity evidence",
                    ));
                }
            }
            ModelClass::HostedApi => match self.identity_evidence {
                IdentityEvidence::ProviderDeclared {
                    provider_model_id_hash,
                } => provider_model_id_hash
                    .validate_non_zero("hosted api provider_model_id_hash must not be zero")?,
                _ => {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted api model class requires provider_declared identity evidence",
                    ));
                }
            },
            ModelClass::OpenWeight | ModelClass::ClosedWeight => match self.identity_evidence {
                IdentityEvidence::LocalFilesHashed {
                    weights_hash,
                    tokenizer_hash,
                    config_hash,
                } => {
                    weights_hash.validate_non_zero("local files weights_hash must not be zero")?;
                    validate_optional_digest(
                        tokenizer_hash,
                        "local files tokenizer_hash must not be zero",
                    )?;
                    validate_optional_digest(
                        config_hash,
                        "local files config_hash must not be zero",
                    )?;
                }
                IdentityEvidence::ContainerHashed { image_hash } => {
                    image_hash.validate_non_zero("container image_hash must not be zero")?;
                }
                _ => {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "open_weight and closed_weight model classes require local_files_hashed or container_hashed identity evidence",
                    ));
                }
            },
        }

        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RequestedOutput {
    FreeText,
    JsonSchema { schema_hash: Sha256Digest },
    ToolCall { tool_spec_hash: Sha256Digest },
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ModelInvocationClaim {
    pub action_hash: Sha256Digest,
    pub messages_hash: Sha256Digest,
    pub system_prompt_hash: Option<Sha256Digest>,
    pub tool_spec_hash: Option<Sha256Digest>,
    pub response_schema_hash: Option<Sha256Digest>,
    pub parameters_hash: Sha256Digest,
    pub requested_output: RequestedOutput,
}

impl ModelInvocationClaim {
    pub fn validate(&self) -> Result<()> {
        self.action_hash
            .validate_non_zero("model invocation action_hash must not be zero")?;
        self.messages_hash
            .validate_non_zero("model invocation messages_hash must not be zero")?;
        self.parameters_hash
            .validate_non_zero("model invocation parameters_hash must not be zero")?;
        validate_optional_digest(
            self.system_prompt_hash,
            "model invocation system_prompt_hash must not be zero",
        )?;
        validate_optional_digest(
            self.tool_spec_hash,
            "model invocation tool_spec_hash must not be zero",
        )?;
        validate_optional_digest(
            self.response_schema_hash,
            "model invocation response_schema_hash must not be zero",
        )?;

        match self.requested_output {
            RequestedOutput::FreeText => Ok(()),
            RequestedOutput::JsonSchema { schema_hash } => {
                schema_hash.validate_non_zero("requested json schema hash must not be zero")?;
                if let Some(response_schema_hash) = self.response_schema_hash {
                    if response_schema_hash != schema_hash {
                        return Err(Error::new(
                            ErrorKind::InvalidValue,
                            "requested json schema hash must match response_schema_hash when both are present",
                        ));
                    }
                }
                Ok(())
            }
            RequestedOutput::ToolCall { tool_spec_hash } => {
                tool_spec_hash.validate_non_zero("requested tool spec hash must not be zero")?;
                if let Some(invocation_tool_hash) = self.tool_spec_hash {
                    if invocation_tool_hash != tool_spec_hash {
                        return Err(Error::new(
                            ErrorKind::InvalidValue,
                            "requested tool spec hash must match tool_spec_hash when both are present",
                        ));
                    }
                }
                Ok(())
            }
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum FinishReason {
    Stop,
    Length,
    ToolCall,
    ContentFilter,
    Error,
    Unknown,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TokenUsage {
    pub input_tokens: Option<u32>,
    pub output_tokens: Option<u32>,
    pub total_tokens: Option<u32>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ModelObservationClaim {
    pub output_text_hash: Option<Sha256Digest>,
    pub structured_output_hash: Option<Sha256Digest>,
    pub provider_metadata_hash: Option<Sha256Digest>,
    pub finish_reason: FinishReason,
    pub usage: TokenUsage,
}

impl ModelObservationClaim {
    pub fn validate(&self) -> Result<()> {
        validate_optional_digest(
            self.output_text_hash,
            "model observation output_text_hash must not be zero",
        )?;
        validate_optional_digest(
            self.structured_output_hash,
            "model observation structured_output_hash must not be zero",
        )?;
        validate_optional_digest(
            self.provider_metadata_hash,
            "model observation provider_metadata_hash must not be zero",
        )?;

        if self.output_text_hash.is_none()
            && self.structured_output_hash.is_none()
            && self.provider_metadata_hash.is_none()
        {
            return Err(Error::new(
                ErrorKind::MissingField,
                "model observation must include at least one evidence hash",
            ));
        }

        if let (Some(total), Some(input), Some(output)) = (
            self.usage.total_tokens,
            self.usage.input_tokens,
            self.usage.output_tokens,
        ) {
            if u64::from(total) < u64::from(input) + u64::from(output) {
                return Err(Error::new(
                    ErrorKind::InvalidValue,
                    "token usage total_tokens must be greater than or equal to input_tokens + output_tokens",
                ));
            }
        }

        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum RuntimeKind {
    DeterministicDemo,
    LocalOpenWeightModel,
    LocalClosedWeightModel,
    HostedModelApi,
    HostedModelGateway,
    ExternalProcess,
    ReplayOnly,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ExecutionTopology {
    RuleBasedLocal,
    LocalProcess,
    LocalContainer,
    RemoteProvider,
    RemoteGateway,
    ExternalSubprocess,
    ReplayFile,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum ReplayStrength {
    NotReplayable,
    DeclaredOnly,
    RequestResponseBound,
    InputWeightsConfigBound,
    FullyReplayable,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DeterminismClaim {
    Unknown,
    BestEffort,
    DeterministicReplay,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum IsolationClaim {
    Unknown,
    Shared,
    DedicatedProcess,
    DedicatedContainer,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DataCollectionPolicy {
    Unknown,
    DeclaredAllow,
    DeclaredDeny,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ProviderRoutingClaim {
    pub fallbacks_allowed: bool,
    pub provider_pinned: bool,
    pub data_collection_policy: DataCollectionPolicy,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct RuntimeClaim {
    pub runtime_kind: RuntimeKind,
    pub execution_topology: ExecutionTopology,
    pub replay_strength: ReplayStrength,
    pub determinism: DeterminismClaim,
    pub isolation: IsolationClaim,
    pub provider_routing: ProviderRoutingClaim,
}

impl RuntimeClaim {
    pub fn validate(&self) -> Result<()> {
        match self.runtime_kind {
            RuntimeKind::DeterministicDemo => {
                if self.execution_topology != ExecutionTopology::RuleBasedLocal {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "deterministic_demo runtime requires rule_based_local execution topology",
                    ));
                }
                if self.replay_strength != ReplayStrength::FullyReplayable {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "deterministic_demo runtime requires fully_replayable replay strength",
                    ));
                }
                if self.determinism != DeterminismClaim::DeterministicReplay {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "deterministic_demo runtime requires deterministic_replay determinism",
                    ));
                }
            }
            RuntimeKind::HostedModelApi => {
                if self.execution_topology != ExecutionTopology::RemoteProvider {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted_model_api runtime requires remote_provider execution topology",
                    ));
                }
                if self.replay_strength == ReplayStrength::FullyReplayable {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted_model_api runtime must not claim fully_replayable replay strength",
                    ));
                }
                if self.determinism == DeterminismClaim::DeterministicReplay {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted_model_api runtime must not claim deterministic_replay determinism",
                    ));
                }
            }
            RuntimeKind::HostedModelGateway => {
                if self.execution_topology != ExecutionTopology::RemoteGateway {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted_model_gateway runtime requires remote_gateway execution topology",
                    ));
                }
                if self.replay_strength == ReplayStrength::FullyReplayable {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted_model_gateway runtime must not claim fully_replayable replay strength",
                    ));
                }
                if self.determinism == DeterminismClaim::DeterministicReplay {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "hosted_model_gateway runtime must not claim deterministic_replay determinism",
                    ));
                }
            }
            RuntimeKind::LocalOpenWeightModel | RuntimeKind::LocalClosedWeightModel => {
                if !matches!(
                    self.execution_topology,
                    ExecutionTopology::LocalProcess | ExecutionTopology::LocalContainer
                ) {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "local model runtimes require local_process or local_container execution topology",
                    ));
                }
            }
            RuntimeKind::ExternalProcess => {
                if self.execution_topology != ExecutionTopology::ExternalSubprocess {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "external_process runtime requires external_subprocess execution topology",
                    ));
                }
            }
            RuntimeKind::ReplayOnly => {
                if self.execution_topology != ExecutionTopology::ReplayFile {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "replay_only runtime requires replay_file execution topology",
                    ));
                }
                if self.replay_strength < ReplayStrength::DeclaredOnly {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "replay_only runtime requires replay strength of declared_only or stronger",
                    ));
                }
            }
        }

        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum PluginApiVersion {
    V1,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MaintainerClass {
    FirstPartyReference,
    ThirdParty,
    UserLocal,
    Unknown,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub enum PluginTrustLevel {
    Untrusted,
    LocallyAllowed,
    FirstPartyReference,
    ThirdPartyTrusted,
    ReproduciblyBuilt,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct NormalizationClaim {
    pub input_normalized: bool,
    pub output_normalized: bool,
    pub raw_request_preserved: bool,
    pub raw_response_preserved: bool,
    pub secrets_redacted: bool,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct PluginClaim<'a> {
    pub plugin_id_hash: Sha256Digest,
    pub plugin_version_hash: Sha256Digest,
    pub plugin_api_version: PluginApiVersion,
    pub maintainer_class: MaintainerClass,
    pub trust_level: PluginTrustLevel,
    pub normalization: NormalizationClaim,
    pub plugin_manifest_hash: Sha256Digest,
    pub plugin_id_hint: BoundedBytes<'a, MAX_PLUGIN_ID_HINT_LEN>,
}

impl<'a> PluginClaim<'a> {
    pub fn validate(&self) -> Result<()> {
        self.plugin_id_hash
            .validate_non_zero("plugin claim plugin_id_hash must not be zero")?;
        self.plugin_version_hash
            .validate_non_zero("plugin claim plugin_version_hash must not be zero")?;
        self.plugin_manifest_hash
            .validate_non_zero("plugin claim plugin_manifest_hash must not be zero")?;

        match self.maintainer_class {
            MaintainerClass::FirstPartyReference => {
                if self.trust_level < PluginTrustLevel::FirstPartyReference {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "first_party_reference maintainers must claim first_party_reference trust or higher",
                    ));
                }
            }
            MaintainerClass::ThirdParty => {
                if self.trust_level == PluginTrustLevel::FirstPartyReference {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "third_party maintainers must not claim first_party_reference trust",
                    ));
                }
            }
            MaintainerClass::UserLocal | MaintainerClass::Unknown => {
                if self.trust_level > PluginTrustLevel::LocallyAllowed {
                    return Err(Error::new(
                        ErrorKind::InvalidValue,
                        "user_local and unknown maintainers must not claim trust above locally_allowed",
                    ));
                }
            }
        }

        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ModelWaist<'a> {
    pub identity: ModelIdentityClaim<'a>,
    pub invocation: ModelInvocationClaim,
    pub observation: ModelObservationClaim,
    pub runtime: RuntimeClaim,
    pub plugin: PluginClaim<'a>,
}

impl<'a> ModelWaist<'a> {
    pub fn validate(&self) -> Result<()> {
        self.identity.validate()?;
        self.invocation.validate()?;
        self.observation.validate()?;
        self.runtime.validate()?;
        self.plugin.validate()?;
        Ok(())
    }
}

impl IdentityEvidence {
    pub const fn local_files_hashed(&self) -> bool {
        matches!(self, Self::LocalFilesHashed { .. })
    }
}
