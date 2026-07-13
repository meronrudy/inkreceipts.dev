use crate::digest::{
    hash_bytes, write_bool, write_field, write_i64, write_optional_field, write_u32, write_u64,
    write_u8, DigestSink, Sha256Sink,
};
use crate::domain::DomainTag;
use crate::error::Result;
use crate::model_waist::{
    DataCollectionPolicy, DeterminismClaim, ExecutionTopology, FinishReason, IdentityEvidence,
    MaintainerClass, ModelClass, ModelWaist, PluginApiVersion, PluginTrustLevel, ReplayStrength,
    RequestedOutput, RuntimeClaim, RuntimeKind,
};
use crate::receipt::ReceiptPayload;
use crate::types::{Decision, Sha256Digest};

fn enum_byte<T>(value: T) -> u8
where
    T: Into<u8>,
{
    value.into()
}

impl From<ModelClass> for u8 {
    fn from(value: ModelClass) -> Self {
        match value {
            ModelClass::OpenWeight => 1,
            ModelClass::ClosedWeight => 2,
            ModelClass::HostedApi => 3,
            ModelClass::Replay => 4,
            ModelClass::DeterministicDemo => 5,
        }
    }
}

impl From<FinishReason> for u8 {
    fn from(value: FinishReason) -> Self {
        match value {
            FinishReason::Stop => 1,
            FinishReason::Length => 2,
            FinishReason::ToolCall => 3,
            FinishReason::ContentFilter => 4,
            FinishReason::Error => 5,
            FinishReason::Unknown => 255,
        }
    }
}

impl From<RuntimeKind> for u8 {
    fn from(value: RuntimeKind) -> Self {
        match value {
            RuntimeKind::DeterministicDemo => 1,
            RuntimeKind::LocalOpenWeightModel => 2,
            RuntimeKind::LocalClosedWeightModel => 3,
            RuntimeKind::HostedModelApi => 4,
            RuntimeKind::HostedModelGateway => 5,
            RuntimeKind::ExternalProcess => 6,
            RuntimeKind::ReplayOnly => 7,
        }
    }
}

impl From<ExecutionTopology> for u8 {
    fn from(value: ExecutionTopology) -> Self {
        match value {
            ExecutionTopology::RuleBasedLocal => 1,
            ExecutionTopology::LocalProcess => 2,
            ExecutionTopology::LocalContainer => 3,
            ExecutionTopology::RemoteProvider => 4,
            ExecutionTopology::RemoteGateway => 5,
            ExecutionTopology::ExternalSubprocess => 6,
            ExecutionTopology::ReplayFile => 7,
        }
    }
}

impl From<ReplayStrength> for u8 {
    fn from(value: ReplayStrength) -> Self {
        match value {
            ReplayStrength::NotReplayable => 1,
            ReplayStrength::DeclaredOnly => 2,
            ReplayStrength::RequestResponseBound => 3,
            ReplayStrength::InputWeightsConfigBound => 4,
            ReplayStrength::FullyReplayable => 5,
        }
    }
}

impl From<DeterminismClaim> for u8 {
    fn from(value: DeterminismClaim) -> Self {
        match value {
            DeterminismClaim::Unknown => 0,
            DeterminismClaim::BestEffort => 1,
            DeterminismClaim::DeterministicReplay => 2,
        }
    }
}

impl From<DataCollectionPolicy> for u8 {
    fn from(value: DataCollectionPolicy) -> Self {
        match value {
            DataCollectionPolicy::Unknown => 0,
            DataCollectionPolicy::DeclaredAllow => 1,
            DataCollectionPolicy::DeclaredDeny => 2,
        }
    }
}

impl From<PluginApiVersion> for u8 {
    fn from(value: PluginApiVersion) -> Self {
        match value {
            PluginApiVersion::V1 => 1,
        }
    }
}

impl From<MaintainerClass> for u8 {
    fn from(value: MaintainerClass) -> Self {
        match value {
            MaintainerClass::FirstPartyReference => 1,
            MaintainerClass::ThirdParty => 2,
            MaintainerClass::UserLocal => 3,
            MaintainerClass::Unknown => 255,
        }
    }
}

impl From<PluginTrustLevel> for u8 {
    fn from(value: PluginTrustLevel) -> Self {
        match value {
            PluginTrustLevel::Untrusted => 0,
            PluginTrustLevel::LocallyAllowed => 1,
            PluginTrustLevel::FirstPartyReference => 2,
            PluginTrustLevel::ThirdPartyTrusted => 3,
            PluginTrustLevel::ReproduciblyBuilt => 4,
        }
    }
}

impl From<Decision> for u8 {
    fn from(value: Decision) -> Self {
        match value {
            Decision::Pass => 1,
            Decision::Warn => 2,
            Decision::Fail => 3,
        }
    }
}

fn write_digest(sink: &mut impl DigestSink, field_id: u16, digest: &Sha256Digest) {
    write_field(sink, field_id, digest.as_bytes());
}

fn write_optional_digest(sink: &mut impl DigestSink, field_id: u16, digest: Option<Sha256Digest>) {
    write_optional_field(
        sink,
        field_id,
        digest
            .as_ref()
            .map(Sha256Digest::as_bytes)
            .map(|bytes| bytes.as_slice()),
    )
}

pub fn write_model_waist_transcript(model: &ModelWaist<'_>, sink: &mut impl DigestSink) {
    write_u8(sink, 1, enum_byte(model.identity.model_class));
    write_digest(sink, 2, &model.identity.model_ref_hash);
    write_field(sink, 3, model.identity.model_slug.as_bytes());
    match model.identity.identity_evidence {
        IdentityEvidence::Declared => write_u8(sink, 4, 0),
        IdentityEvidence::ProviderDeclared {
            provider_model_id_hash,
        } => {
            write_u8(sink, 4, 1);
            write_digest(sink, 5, &provider_model_id_hash);
        }
        IdentityEvidence::LocalFilesHashed {
            weights_hash,
            tokenizer_hash,
            config_hash,
        } => {
            write_u8(sink, 4, 2);
            write_digest(sink, 5, &weights_hash);
            write_optional_digest(sink, 6, tokenizer_hash);
            write_optional_digest(sink, 7, config_hash);
        }
        IdentityEvidence::ContainerHashed { image_hash } => {
            write_u8(sink, 4, 3);
            write_digest(sink, 5, &image_hash);
        }
    }
    write_digest(sink, 8, &model.invocation.action_hash);
    write_digest(sink, 9, &model.invocation.messages_hash);
    write_optional_digest(sink, 10, model.invocation.system_prompt_hash);
    write_optional_digest(sink, 11, model.invocation.tool_spec_hash);
    write_optional_digest(sink, 12, model.invocation.response_schema_hash);
    write_digest(sink, 13, &model.invocation.parameters_hash);
    match model.invocation.requested_output {
        RequestedOutput::FreeText => write_u8(sink, 14, 0),
        RequestedOutput::JsonSchema { schema_hash } => {
            write_u8(sink, 14, 1);
            write_digest(sink, 15, &schema_hash);
        }
        RequestedOutput::ToolCall { tool_spec_hash } => {
            write_u8(sink, 14, 2);
            write_digest(sink, 15, &tool_spec_hash);
        }
    }
    write_optional_digest(sink, 16, model.observation.output_text_hash);
    write_optional_digest(sink, 17, model.observation.structured_output_hash);
    write_optional_digest(sink, 18, model.observation.provider_metadata_hash);
    write_u8(sink, 19, enum_byte(model.observation.finish_reason));
    write_u32(sink, 20, model.observation.usage.input_tokens.unwrap_or(0));
    write_u32(sink, 21, model.observation.usage.output_tokens.unwrap_or(0));
    write_u32(sink, 22, model.observation.usage.total_tokens.unwrap_or(0));
    write_runtime_claim_transcript(&model.runtime, sink, 23);
    write_digest(sink, 30, &model.plugin.plugin_id_hash);
    write_digest(sink, 31, &model.plugin.plugin_version_hash);
    write_u8(sink, 32, enum_byte(model.plugin.plugin_api_version));
    write_u8(sink, 33, enum_byte(model.plugin.maintainer_class));
    write_u8(sink, 34, enum_byte(model.plugin.trust_level));
    write_bool(sink, 35, model.plugin.normalization.input_normalized);
    write_bool(sink, 36, model.plugin.normalization.output_normalized);
    write_bool(sink, 37, model.plugin.normalization.raw_request_preserved);
    write_bool(sink, 38, model.plugin.normalization.raw_response_preserved);
    write_bool(sink, 39, model.plugin.normalization.secrets_redacted);
    write_digest(sink, 40, &model.plugin.plugin_manifest_hash);
    write_field(sink, 41, model.plugin.plugin_id_hint.as_bytes());
}

pub fn write_runtime_claim_transcript(
    runtime: &RuntimeClaim,
    sink: &mut impl DigestSink,
    field_base: u16,
) {
    write_u8(sink, field_base, enum_byte(runtime.runtime_kind));
    write_u8(sink, field_base + 1, enum_byte(runtime.execution_topology));
    write_u8(sink, field_base + 2, enum_byte(runtime.replay_strength));
    write_u8(sink, field_base + 3, enum_byte(runtime.determinism));
    write_bool(
        sink,
        field_base + 4,
        runtime.provider_routing.fallbacks_allowed,
    );
    write_bool(
        sink,
        field_base + 5,
        runtime.provider_routing.provider_pinned,
    );
    write_u8(
        sink,
        field_base + 6,
        enum_byte(runtime.provider_routing.data_collection_policy),
    );
}

pub fn model_waist_hash(model: &ModelWaist<'_>) -> Result<Sha256Digest> {
    model.validate()?;
    let mut sink = Sha256Sink::new(DomainTag::ModelWaistV1);
    write_model_waist_transcript(model, &mut sink);
    Ok(sink.finalize())
}

pub fn write_receipt_transcript(
    payload: &ReceiptPayload<'_>,
    sink: &mut impl DigestSink,
) -> Result<()> {
    write_u8(sink, 1, 1);
    write_field(sink, 2, payload.receipt_id.as_bytes());
    write_field(sink, 3, payload.receipt_profile.as_bytes());
    write_field(sink, 4, payload.action_id.as_bytes());
    write_i64(sink, 5, payload.issued_at.unix_seconds);
    write_u32(sink, 6, payload.issued_at.nanos);
    write_field(sink, 7, payload.issuer.issuer_key_id.as_bytes());
    write_optional_field(
        sink,
        8,
        payload
            .issuer
            .issuer_org_id
            .as_ref()
            .map(|value| value.as_bytes()),
    );
    write_digest(sink, 9, &payload.manifest_hash);
    write_field(sink, 10, payload.policy.policy_id.as_bytes());
    write_field(sink, 11, payload.policy.policy_version.as_bytes());
    write_digest(sink, 12, &payload.policy.policy_hash);
    write_runtime_claim_transcript(&payload.runtime, sink, 13);
    write_model_waist_transcript(&payload.model, sink);
    write_u8(sink, 50, enum_byte(payload.decision));
    write_u64(sink, 51, payload.reasons.items.len() as u64);
    for (index, reason) in payload.reasons.items.iter().enumerate() {
        write_field(sink, 60 + index as u16, reason.as_bytes());
    }
    write_digest(sink, 90, &payload.evidence_summary_hash);
    write_digest(sink, 91, &payload.controls_summary_hash);
    Ok(())
}

pub fn receipt_signing_digest(payload: &ReceiptPayload<'_>) -> Result<Sha256Digest> {
    payload.validate()?;
    let mut sink = Sha256Sink::new(DomainTag::ReceiptCoreV1);
    write_receipt_transcript(payload, &mut sink)?;
    Ok(sink.finalize())
}

pub fn opaque_manifest_digest(bytes: &[u8]) -> Sha256Digest {
    hash_bytes(DomainTag::ReceiptCoreV1, bytes)
}
