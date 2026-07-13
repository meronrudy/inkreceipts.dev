use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use base64::Engine as _;
use ed25519_dalek::{Signer, SigningKey};
use hex::{decode as hex_decode, encode as hex_encode};
use inkreceipts_core::compare::{compare_receipts, ComparisonOut, VerifiedReceiptSummary};
use inkreceipts_core::controls::{ControlObservation, ControlSet};
use inkreceipts_core::limits::{MAX_ARTIFACTS, MAX_PATH_HINT_LEN, MAX_REASONS};
use inkreceipts_core::policy::{
    evaluate_policy, CompiledPolicy, CompiledRule, ConditionNode, ConditionOp, ConditionValue,
    EvaluationOut, PolicyInput, ReasonWriter, RuleEffect,
};
use inkreceipts_core::receipt::{
    build_receipt_payload, IssuerClaim, PolicyBinding, ReasonList, ReceiptInput, ReceiptPayload,
    ReceiptSchemaVersion,
};
use inkreceipts_core::signing::receipt_signing_digest;
use inkreceipts_core::types::{
    BoundedBytes, Decision, Ed25519PublicKey, Ed25519Signature, Sha256Digest, TimestampUtc,
};
use inkreceipts_core::verify::{verify_receipt, TrustedIssuer, VerificationOut};
use inkreceipts_core::{
    controls::{ControlStatus, ControlType},
    manifest::{ArtifactRef, ArtifactType, ManifestBinding, MediaType},
    model_waist::{
        DataCollectionPolicy, DeterminismClaim, ExecutionTopology, FinishReason, IdentityEvidence,
        IsolationClaim, MaintainerClass, ModelClass, ModelIdentityClaim, ModelInvocationClaim,
        ModelObservationClaim, ModelWaist, NormalizationClaim, PluginApiVersion, PluginClaim,
        PluginTrustLevel, ProviderRoutingClaim, ReplayStrength, RequestedOutput, RuntimeClaim,
        RuntimeKind, TokenUsage,
    },
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

const VERSION: &str = env!("CARGO_PKG_VERSION");
const RECEIPT_SCHEMA: &str = "https://inkreceipts.dev/schema/ink_receipt.v2.json";
const MANIFEST_SCHEMA: &str = "https://inkreceipts.dev/schema/ink_manifest.v2.json";
const POLICY_SCHEMA: &str = "https://inkreceipts.dev/schema/ink_policy.v1.json";
const PLUGIN_MANIFEST_SCHEMA: &str = "https://inkreceipts.dev/schema/ink_plugin_manifest.v1.json";
const RECEIPT_KIND: &str = "ink_receipt";
const MANIFEST_KIND: &str = "ink_manifest";
const POLICY_KIND: &str = "ink_policy";
const PLUGIN_MANIFEST_KIND: &str = "ink_plugin_manifest";
const SIGNING_CANONICALIZATION: &str = "INK-CORE-TRANSCRIPT-V1";
const SIGNATURE_ALGORITHM: &str = "Ed25519";
const DEFAULT_PROFILE: &str = "thin-waist-v2";
const DEFAULT_POLICY_VERSION: &str = "1.0.0";
const DEFAULT_ORG: &str = "ink-labs";
const DEFAULT_KEY_ID: &str = "ink-dev:reference";
const DEV_SIGNING_KEY_BYTES: [u8; 32] = [7u8; 32];

macro_rules! impl_bidirectional_enum {
    ($doc:ident, $core:path, { $($variant:ident),+ $(,)? }) => {
        impl From<$doc> for $core {
            fn from(value: $doc) -> Self {
                match value {
                    $( $doc::$variant => <$core>::$variant, )+
                }
            }
        }

        impl From<$core> for $doc {
            fn from(value: $core) -> Self {
                match value {
                    $( <$core>::$variant => $doc::$variant, )+
                }
            }
        }
    };
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HostError {
    pub kind: String,
    pub message: String,
}

impl HostError {
    pub fn new(kind: &str, message: impl Into<String>) -> Self {
        Self {
            kind: kind.to_string(),
            message: message.into(),
        }
    }
}

impl fmt::Display for HostError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}: {}", self.kind, self.message)
    }
}

impl std::error::Error for HostError {}

type Result<T> = std::result::Result<T, HostError>;

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum DecisionDocument {
    Pass,
    Warn,
    Fail,
}

impl_bidirectional_enum!(DecisionDocument, Decision, { Pass, Warn, Fail });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum ModelClassDocument {
    OpenWeight,
    ClosedWeight,
    HostedApi,
    Replay,
    DeterministicDemo,
}

impl_bidirectional_enum!(ModelClassDocument, ModelClass, {
    OpenWeight,
    ClosedWeight,
    HostedApi,
    Replay,
    DeterministicDemo
});

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum RuntimeKindDocument {
    DeterministicDemo,
    LocalOpenWeightModel,
    LocalClosedWeightModel,
    HostedModelApi,
    HostedModelGateway,
    ExternalProcess,
    ReplayOnly,
}

impl_bidirectional_enum!(RuntimeKindDocument, RuntimeKind, {
    DeterministicDemo,
    LocalOpenWeightModel,
    LocalClosedWeightModel,
    HostedModelApi,
    HostedModelGateway,
    ExternalProcess,
    ReplayOnly
});

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum ExecutionTopologyDocument {
    RuleBasedLocal,
    LocalProcess,
    LocalContainer,
    RemoteProvider,
    RemoteGateway,
    ExternalSubprocess,
    ReplayFile,
}

impl_bidirectional_enum!(ExecutionTopologyDocument, ExecutionTopology, {
    RuleBasedLocal,
    LocalProcess,
    LocalContainer,
    RemoteProvider,
    RemoteGateway,
    ExternalSubprocess,
    ReplayFile
});

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub enum ReplayStrengthDocument {
    NotReplayable,
    DeclaredOnly,
    RequestResponseBound,
    InputWeightsConfigBound,
    FullyReplayable,
}

impl_bidirectional_enum!(ReplayStrengthDocument, ReplayStrength, {
    NotReplayable,
    DeclaredOnly,
    RequestResponseBound,
    InputWeightsConfigBound,
    FullyReplayable
});

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum DeterminismClaimDocument {
    Unknown,
    BestEffort,
    DeterministicReplay,
}

impl_bidirectional_enum!(DeterminismClaimDocument, DeterminismClaim, { Unknown, BestEffort, DeterministicReplay });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum IsolationClaimDocument {
    Unknown,
    Shared,
    DedicatedProcess,
    DedicatedContainer,
}

impl_bidirectional_enum!(IsolationClaimDocument, IsolationClaim, { Unknown, Shared, DedicatedProcess, DedicatedContainer });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum DataCollectionPolicyDocument {
    Unknown,
    DeclaredAllow,
    DeclaredDeny,
}

impl_bidirectional_enum!(DataCollectionPolicyDocument, DataCollectionPolicy, { Unknown, DeclaredAllow, DeclaredDeny });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum PluginApiVersionDocument {
    V1,
}

impl_bidirectional_enum!(PluginApiVersionDocument, PluginApiVersion, { V1 });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum MaintainerClassDocument {
    FirstPartyReference,
    ThirdParty,
    UserLocal,
    Unknown,
}

impl_bidirectional_enum!(MaintainerClassDocument, MaintainerClass, { FirstPartyReference, ThirdParty, UserLocal, Unknown });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub enum PluginTrustLevelDocument {
    Untrusted,
    LocallyAllowed,
    FirstPartyReference,
    ThirdPartyTrusted,
    ReproduciblyBuilt,
}

impl_bidirectional_enum!(PluginTrustLevelDocument, PluginTrustLevel, {
    Untrusted,
    LocallyAllowed,
    FirstPartyReference,
    ThirdPartyTrusted,
    ReproduciblyBuilt
});

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum FinishReasonDocument {
    Stop,
    Length,
    ToolCall,
    ContentFilter,
    Error,
    Unknown,
}

impl_bidirectional_enum!(FinishReasonDocument, FinishReason, { Stop, Length, ToolCall, ContentFilter, Error, Unknown });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum ArtifactTypeDocument {
    Manifest,
    ModelInput,
    ModelOutput,
    Policy,
    ControlEvidence,
    Other,
}

impl_bidirectional_enum!(ArtifactTypeDocument, ArtifactType, { Manifest, ModelInput, ModelOutput, Policy, ControlEvidence, Other });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum ControlTypeDocument {
    HumanReview,
    Approval,
    DualControl,
    PolicyException,
    SupervisorOverride,
    ExternalAudit,
}

impl_bidirectional_enum!(ControlTypeDocument, ControlType, {
    HumanReview,
    Approval,
    DualControl,
    PolicyException,
    SupervisorOverride,
    ExternalAudit
});

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum ControlStatusDocument {
    Present,
    Approved,
    Rejected,
    Expired,
    Invalid,
}

impl_bidirectional_enum!(ControlStatusDocument, ControlStatus, { Present, Approved, Rejected, Expired, Invalid });

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum RequestedOutputKindDocument {
    FreeText,
    JsonSchema,
    ToolCall,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct DigestReference {
    pub algorithm: String,
    pub digest: String,
}

impl DigestReference {
    fn sha256_hex(bytes: &[u8]) -> Self {
        Self {
            algorithm: "sha-256".to_string(),
            digest: hex_encode(sha256_bytes(bytes)),
        }
    }

    fn from_core(digest: Sha256Digest) -> Self {
        Self {
            algorithm: "sha-256".to_string(),
            digest: hex_encode(digest.as_bytes()),
        }
    }

    fn to_core(&self) -> Result<Sha256Digest> {
        if self.algorithm != "sha-256" {
            return Err(HostError::new(
                "schema",
                "only sha-256 digests are supported",
            ));
        }
        let bytes = hex_decode(&self.digest)
            .map_err(|err| HostError::new("schema", format!("invalid digest hex: {err}")))?;
        if bytes.len() != 32 {
            return Err(HostError::new("schema", "sha-256 digests must be 32 bytes"));
        }
        let mut array = [0u8; 32];
        array.copy_from_slice(&bytes);
        Ok(Sha256Digest::from_array(array))
    }
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
pub struct TimestampDocument {
    pub unix_seconds: i64,
    pub nanos: u32,
}

impl TimestampDocument {
    fn now() -> Result<Self> {
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(|err| {
                HostError::new("clock", format!("system clock is before unix epoch: {err}"))
            })?;
        Ok(Self {
            unix_seconds: now.as_secs() as i64,
            nanos: now.subsec_nanos(),
        })
    }

    fn into_core(self) -> Result<TimestampUtc> {
        TimestampUtc::new(self.unix_seconds, self.nanos)
            .map_err(|err| HostError::new("clock", err.context))
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProviderRoutingClaimDocument {
    pub fallbacks_allowed: bool,
    pub provider_pinned: bool,
    pub data_collection_policy: DataCollectionPolicyDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RuntimeClaimDocument {
    pub runtime_kind: RuntimeKindDocument,
    pub execution_topology: ExecutionTopologyDocument,
    pub replay_strength: ReplayStrengthDocument,
    pub determinism: DeterminismClaimDocument,
    pub isolation: IsolationClaimDocument,
    pub provider_routing: ProviderRoutingClaimDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum IdentityEvidenceDocument {
    Declared,
    ProviderDeclared {
        provider_model_id_hash: DigestReference,
    },
    LocalFilesHashed {
        weights_hash: DigestReference,
        tokenizer_hash: Option<DigestReference>,
        config_hash: Option<DigestReference>,
    },
    ContainerHashed {
        image_hash: DigestReference,
    },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelIdentityClaimDocument {
    pub model_class: ModelClassDocument,
    pub model_ref_hash: DigestReference,
    pub model_slug: String,
    pub identity_evidence: IdentityEvidenceDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RequestedOutputDocument {
    pub kind: RequestedOutputKindDocument,
    pub schema_hash: Option<DigestReference>,
    pub tool_spec_hash: Option<DigestReference>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelInvocationClaimDocument {
    pub action_hash: DigestReference,
    pub messages_hash: DigestReference,
    pub system_prompt_hash: Option<DigestReference>,
    pub tool_spec_hash: Option<DigestReference>,
    pub response_schema_hash: Option<DigestReference>,
    pub parameters_hash: DigestReference,
    pub requested_output: RequestedOutputDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TokenUsageDocument {
    pub input_tokens: Option<u32>,
    pub output_tokens: Option<u32>,
    pub total_tokens: Option<u32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelObservationClaimDocument {
    pub output_text_hash: Option<DigestReference>,
    pub structured_output_hash: Option<DigestReference>,
    pub provider_metadata_hash: Option<DigestReference>,
    pub finish_reason: FinishReasonDocument,
    pub usage: TokenUsageDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NormalizationClaimDocument {
    pub input_normalized: bool,
    pub output_normalized: bool,
    pub raw_request_preserved: bool,
    pub raw_response_preserved: bool,
    pub secrets_redacted: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PluginClaimDocument {
    pub plugin_id_hash: DigestReference,
    pub plugin_version_hash: DigestReference,
    pub plugin_api_version: PluginApiVersionDocument,
    pub maintainer_class: MaintainerClassDocument,
    pub trust_level: PluginTrustLevelDocument,
    pub normalization: NormalizationClaimDocument,
    pub plugin_manifest_hash: DigestReference,
    pub plugin_id_hint: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelWaistDocument {
    pub identity: ModelIdentityClaimDocument,
    pub invocation: ModelInvocationClaimDocument,
    pub observation: ModelObservationClaimDocument,
    pub runtime: RuntimeClaimDocument,
    pub plugin: PluginClaimDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IssuerDocument {
    pub key_id: String,
    pub organization_id: Option<String>,
    pub public_key: String,
    pub trust_tier: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PolicyBindingDocument {
    pub id: String,
    pub version: String,
    pub policy_hash: DigestReference,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SigningDocument {
    pub canonicalization: String,
    pub payload_hash: DigestReference,
    pub algorithm: String,
    pub key_id: String,
    pub signature: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ReceiptDocument {
    pub kind: String,
    pub schema: String,
    pub schema_version: String,
    pub receipt_id: String,
    pub receipt_profile: String,
    pub action_id: String,
    pub issued_at: TimestampDocument,
    pub issuer: IssuerDocument,
    pub manifest_hash: DigestReference,
    pub policy: PolicyBindingDocument,
    pub runtime: RuntimeClaimDocument,
    pub model: ModelWaistDocument,
    pub decision: DecisionDocument,
    pub reasons: Vec<String>,
    pub evidence_summary_hash: DigestReference,
    pub controls_summary_hash: DigestReference,
    pub signing: SigningDocument,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ArtifactDocument {
    pub artifact_type: ArtifactTypeDocument,
    pub media_type: String,
    pub path: String,
    pub path_hash: DigestReference,
    pub size_bytes: u64,
    pub content_hash: DigestReference,
    pub schema_hash: Option<DigestReference>,
    pub path_hint: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ManifestDocument {
    pub kind: String,
    pub schema: String,
    pub schema_version: String,
    pub action_id: String,
    pub manifest_hash: DigestReference,
    pub artifacts: Vec<ArtifactDocument>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ControlObservationDocument {
    pub control_type: ControlTypeDocument,
    pub action_hash: DigestReference,
    pub status: ControlStatusDocument,
    pub actor_hash: DigestReference,
    pub observed_at: TimestampDocument,
    pub evidence_hash: Option<DigestReference>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(tag = "op", rename_all = "snake_case")]
pub enum ConditionSpec {
    Always,
    RuntimeKindEquals {
        value: RuntimeKindDocument,
    },
    ReplayStrengthAtLeast {
        value: ReplayStrengthDocument,
    },
    ModelClassEquals {
        value: ModelClassDocument,
    },
    OutputSchemaEquals {
        value: DigestReference,
    },
    RequiresHumanReview,
    ControlPresent {
        value: ControlTypeDocument,
    },
    ControlAbsent {
        value: ControlTypeDocument,
    },
    ProviderFallbacksAllowed {
        value: bool,
    },
    LocalFilesHashed {
        value: bool,
    },
    PluginTrustLevelAtLeast {
        value: PluginTrustLevelDocument,
    },
    And {
        left: Box<ConditionSpec>,
        right: Box<ConditionSpec>,
    },
    Or {
        left: Box<ConditionSpec>,
        right: Box<ConditionSpec>,
    },
    Not {
        inner: Box<ConditionSpec>,
    },
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PolicyRuleDocument {
    pub id: String,
    pub priority: u16,
    pub effect: DecisionDocument,
    pub reason_code: String,
    pub condition: ConditionSpec,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PolicyDocument {
    pub kind: String,
    pub schema: String,
    pub schema_version: String,
    pub id: String,
    pub version: String,
    pub default_decision: DecisionDocument,
    pub rules: Vec<PolicyRuleDocument>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PluginManifestDocument {
    pub kind: String,
    pub schema: String,
    pub schema_version: String,
    pub plugin_id: String,
    pub version: String,
    pub plugin_api_version: PluginApiVersionDocument,
    pub maintainer_class: MaintainerClassDocument,
    pub trust_level: PluginTrustLevelDocument,
    pub loading_mode: String,
    pub future_abi: String,
    pub description: String,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum AdapterName {
    DeterministicDemo,
    ReplayFixture,
    OpenrouterReference,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GateRequest {
    pub adapter: AdapterName,
    pub receipt_id: Option<String>,
    pub action_id: Option<String>,
    pub receipt_profile: Option<String>,
    pub policy: Option<PolicyDocument>,
    #[serde(default)]
    pub requires_human_review: bool,
    #[serde(default)]
    pub controls: Vec<ControlObservationDocument>,
    #[serde(default)]
    pub issuer_organization_id: Option<String>,
    #[serde(default)]
    pub input: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VerificationFinding {
    pub severity: String,
    pub code: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VerificationReport {
    pub report_version: String,
    pub receipt_id: String,
    pub status: DecisionDocument,
    pub decision: DecisionDocument,
    pub signature_valid: bool,
    pub issuer_trusted: bool,
    pub payload_hash_matches: bool,
    pub reasons: Vec<String>,
    pub findings: Vec<VerificationFinding>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ComparisonReport {
    pub comparable: bool,
    pub same_action: bool,
    pub same_manifest: bool,
    pub same_policy: bool,
    pub same_model: bool,
    pub same_decision: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DoctorReport {
    pub status: String,
    pub version: String,
    pub built_in_adapters: Vec<String>,
    pub plugin_runtime: String,
    pub py_bridge: String,
    pub signer: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GateResult {
    pub receipt: ReceiptDocument,
    pub manifest: ManifestDocument,
    pub policy: PolicyDocument,
    pub plugin_manifest: PluginManifestDocument,
    pub verification: VerificationReport,
    pub artifacts_written: Vec<String>,
}

#[derive(Debug, Clone)]
struct ArtifactMaterial {
    artifact_type: ArtifactTypeDocument,
    media_type: String,
    path: String,
    schema_url: Option<String>,
    bytes: Vec<u8>,
}

#[derive(Debug, Clone)]
struct NormalizedBundle {
    runtime: RuntimeClaimDocument,
    model: ModelWaistDocument,
    plugin_manifest: PluginManifestDocument,
    artifacts: Vec<ArtifactMaterial>,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
struct DeterministicDemoInput {
    #[serde(default)]
    prompt: Option<String>,
    #[serde(default)]
    output_text: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct ReplayFixtureInput {
    model: ModelWaistDocument,
    #[serde(default)]
    artifacts: Vec<ReplayArtifactInput>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct ReplayArtifactInput {
    artifact_type: ArtifactTypeDocument,
    media_type: String,
    path: String,
    #[serde(default)]
    schema_url: Option<String>,
    value: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct OpenrouterReferenceInput {
    model_slug: String,
    provider_model_id: String,
    request: Value,
    response: Value,
    #[serde(default)]
    output_text: Option<String>,
    #[serde(default)]
    structured_output: Option<Value>,
    #[serde(default)]
    provider_metadata: Option<Value>,
    #[serde(default)]
    provider_pinned: bool,
    #[serde(default)]
    fallbacks_allowed: bool,
}

#[derive(Debug, Clone)]
struct CompiledPolicyBundle {
    sorted_rules: Vec<PolicyRuleDocument>,
    conditions: Vec<ConditionNode>,
}

fn dev_signing_key() -> SigningKey {
    SigningKey::from_bytes(&DEV_SIGNING_KEY_BYTES)
}

fn dev_public_key_base64() -> String {
    URL_SAFE_NO_PAD.encode(dev_signing_key().verifying_key().as_bytes())
}

fn digest_from_text(text: &str) -> Sha256Digest {
    let mut hasher = Sha256::new();
    hasher.update(text.as_bytes());
    let digest = hasher.finalize();
    let mut bytes = [0u8; 32];
    bytes.copy_from_slice(&digest);
    Sha256Digest::from_array(bytes)
}

fn sha256_bytes(bytes: &[u8]) -> [u8; 32] {
    let mut hasher = Sha256::new();
    hasher.update(bytes);
    let digest = hasher.finalize();
    let mut out = [0u8; 32];
    out.copy_from_slice(&digest);
    out
}

fn bounded<'a, const N: usize>(value: &'a str, field: &'static str) -> Result<BoundedBytes<'a, N>> {
    BoundedBytes::new(value.as_bytes())
        .map_err(|err| HostError::new("bounds", format!("{field}: {}", err.context)))
}

fn rule_effect(decision: DecisionDocument) -> RuleEffect {
    match decision {
        DecisionDocument::Pass => RuleEffect::Pass,
        DecisionDocument::Warn => RuleEffect::Warn,
        DecisionDocument::Fail => RuleEffect::Fail,
    }
}

fn digest_json<T: Serialize>(value: &T) -> Result<Sha256Digest> {
    let bytes = serde_json::to_vec(value)
        .map_err(|err| HostError::new("json", format!("failed to serialize for digest: {err}")))?;
    Ok(Sha256Digest::from_array(sha256_bytes(&bytes)))
}

fn digest_reference_json<T: Serialize>(value: &T) -> Result<DigestReference> {
    let bytes = serde_json::to_vec(value)
        .map_err(|err| HostError::new("json", format!("failed to serialize for digest: {err}")))?;
    Ok(DigestReference::sha256_hex(&bytes))
}

fn render_json<T: Serialize>(value: &T) -> Result<String> {
    serde_json::to_string_pretty(value)
        .map_err(|err| HostError::new("json", format!("failed to render json: {err}")))
}

fn parse_json<T: for<'de> Deserialize<'de>>(text: &str) -> Result<T> {
    serde_json::from_str(text).map_err(|err| HostError::new("json", format!("invalid json: {err}")))
}

fn parse_path_or_json<T: for<'de> Deserialize<'de>>(input: &str) -> Result<T> {
    let trimmed = input.trim_start();
    if trimmed.starts_with('{') || trimmed.starts_with('[') {
        return parse_json(input);
    }
    let text = fs::read_to_string(input)
        .map_err(|err| HostError::new("io", format!("failed to read {input}: {err}")))?;
    parse_json(&text)
}

fn safe_join(root: &Path, relative: &str) -> Result<PathBuf> {
    fs::create_dir_all(root).map_err(|err| {
        HostError::new("io", format!("failed to create {}: {err}", root.display()))
    })?;
    let joined = root.join(relative);
    let normalized = joined
        .components()
        .fold(PathBuf::new(), |mut acc, component| {
            match component {
                std::path::Component::ParentDir => {
                    acc.pop();
                }
                std::path::Component::CurDir => {}
                other => acc.push(other.as_os_str()),
            }
            acc
        });
    let root_canonical = fs::canonicalize(root).map_err(|err| {
        HostError::new(
            "io",
            format!("failed to canonicalize root {}: {err}", root.display()),
        )
    })?;
    let parent = normalized.parent().unwrap_or(root);
    fs::create_dir_all(parent).map_err(|err| {
        HostError::new(
            "io",
            format!("failed to prepare {}: {err}", parent.display()),
        )
    })?;
    let parent_canonical = fs::canonicalize(parent).map_err(|err| {
        HostError::new(
            "io",
            format!("failed to canonicalize {}: {err}", parent.display()),
        )
    })?;
    if !parent_canonical.starts_with(&root_canonical) {
        return Err(HostError::new(
            "io",
            "path escapes the configured output root",
        ));
    }
    Ok(normalized)
}

fn redact_json(value: &Value) -> Value {
    match value {
        Value::Object(map) => {
            let mut redacted = serde_json::Map::new();
            for (key, item) in map {
                let lowered = key.to_ascii_lowercase();
                if matches!(
                    lowered.as_str(),
                    "authorization" | "api_key" | "api-key" | "token" | "bearer_token"
                ) {
                    redacted.insert(key.clone(), Value::String("REDACTED".to_string()));
                } else {
                    redacted.insert(key.clone(), redact_json(item));
                }
            }
            Value::Object(redacted)
        }
        Value::Array(items) => Value::Array(items.iter().map(redact_json).collect()),
        other => other.clone(),
    }
}

fn default_receipt_id() -> Result<String> {
    let timestamp = TimestampDocument::now()?;
    Ok(format!("ir_{}_{}", timestamp.unix_seconds, timestamp.nanos))
}

fn default_action_id() -> Result<String> {
    let timestamp = TimestampDocument::now()?;
    Ok(format!(
        "action_{}_{}",
        timestamp.unix_seconds, timestamp.nanos
    ))
}

fn default_policy_for(adapter: AdapterName) -> PolicyDocument {
    let (id, rules) = match adapter {
        AdapterName::DeterministicDemo => (
            "deterministic-demo",
            vec![PolicyRuleDocument {
                id: "demo-runtime".to_string(),
                priority: 0,
                effect: DecisionDocument::Pass,
                reason_code: "DETERMINISTIC_DEMO_OK".to_string(),
                condition: ConditionSpec::RuntimeKindEquals {
                    value: RuntimeKindDocument::DeterministicDemo,
                },
            }],
        ),
        AdapterName::ReplayFixture => (
            "replay-fixture",
            vec![PolicyRuleDocument {
                id: "replay-bound".to_string(),
                priority: 0,
                effect: DecisionDocument::Pass,
                reason_code: "REPLAY_BOUND".to_string(),
                condition: ConditionSpec::ReplayStrengthAtLeast {
                    value: ReplayStrengthDocument::RequestResponseBound,
                },
            }],
        ),
        AdapterName::OpenrouterReference => (
            "openrouter-reference",
            vec![
                PolicyRuleDocument {
                    id: "no-fallbacks".to_string(),
                    priority: 0,
                    effect: DecisionDocument::Fail,
                    reason_code: "HOSTED_FALLBACK_FORBIDDEN".to_string(),
                    condition: ConditionSpec::ProviderFallbacksAllowed { value: true },
                },
                PolicyRuleDocument {
                    id: "hosted-api-bound".to_string(),
                    priority: 1,
                    effect: DecisionDocument::Pass,
                    reason_code: "HOSTED_API_REQUEST_BOUND".to_string(),
                    condition: ConditionSpec::And {
                        left: Box::new(ConditionSpec::RuntimeKindEquals {
                            value: RuntimeKindDocument::HostedModelApi,
                        }),
                        right: Box::new(ConditionSpec::ReplayStrengthAtLeast {
                            value: ReplayStrengthDocument::RequestResponseBound,
                        }),
                    },
                },
            ],
        ),
    };

    PolicyDocument {
        kind: POLICY_KIND.to_string(),
        schema: POLICY_SCHEMA.to_string(),
        schema_version: "1.0.0".to_string(),
        id: id.to_string(),
        version: DEFAULT_POLICY_VERSION.to_string(),
        default_decision: DecisionDocument::Warn,
        rules,
    }
}

fn plugin_manifest_for(adapter: AdapterName) -> PluginManifestDocument {
    let (plugin_id, description) = match adapter {
        AdapterName::DeterministicDemo => (
            "builtin.deterministic_demo",
            "Calibrated deterministic demo adapter bundled with the Rust host.",
        ),
        AdapterName::ReplayFixture => (
            "builtin.replay_fixture",
            "Offline replay/reference adapter bundled with the Rust host.",
        ),
        AdapterName::OpenrouterReference => (
            "builtin.openrouter_reference",
            "Built-in OpenRouter reference adapter used to normalize hosted request/response evidence.",
        ),
    };
    PluginManifestDocument {
        kind: PLUGIN_MANIFEST_KIND.to_string(),
        schema: PLUGIN_MANIFEST_SCHEMA.to_string(),
        schema_version: "1.0.0".to_string(),
        plugin_id: plugin_id.to_string(),
        version: VERSION.to_string(),
        plugin_api_version: PluginApiVersionDocument::V1,
        maintainer_class: MaintainerClassDocument::FirstPartyReference,
        trust_level: PluginTrustLevelDocument::FirstPartyReference,
        loading_mode: "builtin_reference".to_string(),
        future_abi: "wasi_component_v1_deferred".to_string(),
        description: description.to_string(),
    }
}

fn deterministic_demo_bundle(input: DeterministicDemoInput) -> Result<NormalizedBundle> {
    let prompt = input.prompt.unwrap_or_else(|| {
        "Route the decision through the calibrated deterministic demo.".to_string()
    });
    let output_text = input
        .output_text
        .unwrap_or_else(|| "{\"decision\":\"allow\",\"reason\":\"deterministic\"}".to_string());
    let prompt_json = json!({ "prompt": prompt });
    let output_json = json!({ "output_text": output_text });
    let request_bytes = serde_json::to_vec(&prompt_json).map_err(|err| {
        HostError::new("json", format!("demo request serialization failed: {err}"))
    })?;
    let response_bytes = serde_json::to_vec(&output_json).map_err(|err| {
        HostError::new("json", format!("demo response serialization failed: {err}"))
    })?;
    let plugin_manifest = plugin_manifest_for(AdapterName::DeterministicDemo);
    let plugin_manifest_hash = digest_reference_json(&plugin_manifest)?;
    let model = ModelWaistDocument {
        identity: ModelIdentityClaimDocument {
            model_class: ModelClassDocument::DeterministicDemo,
            model_ref_hash: DigestReference::sha256_hex(b"builtin:deterministic_demo"),
            model_slug: "builtin.deterministic_demo".to_string(),
            identity_evidence: IdentityEvidenceDocument::Declared,
        },
        invocation: ModelInvocationClaimDocument {
            action_hash: DigestReference::sha256_hex(b"deterministic-demo"),
            messages_hash: DigestReference::sha256_hex(&request_bytes),
            system_prompt_hash: Some(DigestReference::sha256_hex(prompt.as_bytes())),
            tool_spec_hash: None,
            response_schema_hash: Some(DigestReference::sha256_hex(br#"{"type":"object"}"#)),
            parameters_hash: DigestReference::sha256_hex(br#"{"temperature":0.0}"#),
            requested_output: RequestedOutputDocument {
                kind: RequestedOutputKindDocument::JsonSchema,
                schema_hash: Some(DigestReference::sha256_hex(br#"{"type":"object"}"#)),
                tool_spec_hash: None,
            },
        },
        observation: ModelObservationClaimDocument {
            output_text_hash: Some(DigestReference::sha256_hex(output_text.as_bytes())),
            structured_output_hash: Some(DigestReference::sha256_hex(&response_bytes)),
            provider_metadata_hash: None,
            finish_reason: FinishReasonDocument::Stop,
            usage: TokenUsageDocument {
                input_tokens: Some(12),
                output_tokens: Some(8),
                total_tokens: Some(20),
            },
        },
        runtime: RuntimeClaimDocument {
            runtime_kind: RuntimeKindDocument::DeterministicDemo,
            execution_topology: ExecutionTopologyDocument::RuleBasedLocal,
            replay_strength: ReplayStrengthDocument::FullyReplayable,
            determinism: DeterminismClaimDocument::DeterministicReplay,
            isolation: IsolationClaimDocument::DedicatedProcess,
            provider_routing: ProviderRoutingClaimDocument {
                fallbacks_allowed: false,
                provider_pinned: true,
                data_collection_policy: DataCollectionPolicyDocument::DeclaredDeny,
            },
        },
        plugin: PluginClaimDocument {
            plugin_id_hash: DigestReference::sha256_hex(plugin_manifest.plugin_id.as_bytes()),
            plugin_version_hash: DigestReference::sha256_hex(plugin_manifest.version.as_bytes()),
            plugin_api_version: PluginApiVersionDocument::V1,
            maintainer_class: MaintainerClassDocument::FirstPartyReference,
            trust_level: PluginTrustLevelDocument::FirstPartyReference,
            normalization: NormalizationClaimDocument {
                input_normalized: true,
                output_normalized: true,
                raw_request_preserved: true,
                raw_response_preserved: true,
                secrets_redacted: true,
            },
            plugin_manifest_hash,
            plugin_id_hint: plugin_manifest.plugin_id.clone(),
        },
    };

    Ok(NormalizedBundle {
        runtime: model.runtime.clone(),
        model,
        plugin_manifest,
        artifacts: vec![
            ArtifactMaterial {
                artifact_type: ArtifactTypeDocument::ModelInput,
                media_type: "application/json".to_string(),
                path: "artifacts/demo_request.json".to_string(),
                schema_url: None,
                bytes: request_bytes,
            },
            ArtifactMaterial {
                artifact_type: ArtifactTypeDocument::ModelOutput,
                media_type: "application/json".to_string(),
                path: "artifacts/demo_response.json".to_string(),
                schema_url: None,
                bytes: response_bytes,
            },
        ],
    })
}

fn replay_fixture_bundle(input: ReplayFixtureInput) -> Result<NormalizedBundle> {
    let plugin_manifest = plugin_manifest_for(AdapterName::ReplayFixture);
    let artifacts = input
        .artifacts
        .into_iter()
        .map(|artifact| {
            let bytes = serde_json::to_vec(&artifact.value).map_err(|err| {
                HostError::new(
                    "json",
                    format!("failed to serialize replay artifact: {err}"),
                )
            })?;
            Ok(ArtifactMaterial {
                artifact_type: artifact.artifact_type,
                media_type: artifact.media_type,
                path: artifact.path,
                schema_url: artifact.schema_url,
                bytes,
            })
        })
        .collect::<Result<Vec<_>>>()?;
    Ok(NormalizedBundle {
        runtime: input.model.runtime.clone(),
        model: input.model,
        plugin_manifest,
        artifacts,
    })
}

fn maybe_extract_openai_text(response: &Value) -> Option<String> {
    response
        .pointer("/choices/0/message/content")
        .and_then(Value::as_str)
        .map(ToString::to_string)
        .or_else(|| {
            response
                .get("output_text")
                .and_then(Value::as_str)
                .map(ToString::to_string)
        })
}

fn openrouter_reference_bundle(input: OpenrouterReferenceInput) -> Result<NormalizedBundle> {
    let redacted_request = redact_json(&input.request);
    let response = input.response.clone();
    let plugin_manifest = plugin_manifest_for(AdapterName::OpenrouterReference);
    let plugin_manifest_hash = digest_reference_json(&plugin_manifest)?;
    let output_text = input
        .output_text
        .or_else(|| maybe_extract_openai_text(&response))
        .unwrap_or_else(|| "openrouter-output-unavailable".to_string());
    let structured_output = input
        .structured_output
        .unwrap_or_else(|| json!({ "output_text": output_text }));
    let provider_metadata = input
        .provider_metadata
        .unwrap_or_else(|| json!({ "provider_model_id": input.provider_model_id }));
    let request_bytes = serde_json::to_vec(&redacted_request).map_err(|err| {
        HostError::new(
            "json",
            format!("failed to serialize openrouter request: {err}"),
        )
    })?;
    let response_bytes = serde_json::to_vec(&response).map_err(|err| {
        HostError::new(
            "json",
            format!("failed to serialize openrouter response: {err}"),
        )
    })?;
    let messages_value = redacted_request
        .get("messages")
        .cloned()
        .unwrap_or(Value::Null);
    let parameters_value = json!({
        "model": input.model_slug,
        "temperature": redacted_request.get("temperature").cloned(),
        "top_p": redacted_request.get("top_p").cloned(),
        "response_format": redacted_request.get("response_format").cloned(),
    });

    let model = ModelWaistDocument {
        identity: ModelIdentityClaimDocument {
            model_class: ModelClassDocument::HostedApi,
            model_ref_hash: DigestReference::sha256_hex(input.model_slug.as_bytes()),
            model_slug: input.model_slug,
            identity_evidence: IdentityEvidenceDocument::ProviderDeclared {
                provider_model_id_hash: DigestReference::sha256_hex(
                    input.provider_model_id.as_bytes(),
                ),
            },
        },
        invocation: ModelInvocationClaimDocument {
            action_hash: DigestReference::sha256_hex(b"openrouter-reference"),
            messages_hash: digest_reference_json(&messages_value)?,
            system_prompt_hash: redacted_request
                .pointer("/messages/0/content")
                .and_then(Value::as_str)
                .map(|text| DigestReference::sha256_hex(text.as_bytes())),
            tool_spec_hash: redacted_request
                .get("tools")
                .map(digest_reference_json)
                .transpose()?,
            response_schema_hash: redacted_request
                .get("response_format")
                .map(digest_reference_json)
                .transpose()?,
            parameters_hash: digest_reference_json(&parameters_value)?,
            requested_output: RequestedOutputDocument {
                kind: if redacted_request.get("tools").is_some() {
                    RequestedOutputKindDocument::ToolCall
                } else if redacted_request.get("response_format").is_some() {
                    RequestedOutputKindDocument::JsonSchema
                } else {
                    RequestedOutputKindDocument::FreeText
                },
                schema_hash: redacted_request
                    .get("response_format")
                    .map(digest_reference_json)
                    .transpose()?,
                tool_spec_hash: redacted_request
                    .get("tools")
                    .map(digest_reference_json)
                    .transpose()?,
            },
        },
        observation: ModelObservationClaimDocument {
            output_text_hash: Some(DigestReference::sha256_hex(output_text.as_bytes())),
            structured_output_hash: Some(digest_reference_json(&structured_output)?),
            provider_metadata_hash: Some(digest_reference_json(&provider_metadata)?),
            finish_reason: FinishReasonDocument::Stop,
            usage: TokenUsageDocument {
                input_tokens: response
                    .pointer("/usage/prompt_tokens")
                    .and_then(Value::as_u64)
                    .map(|value| value as u32),
                output_tokens: response
                    .pointer("/usage/completion_tokens")
                    .and_then(Value::as_u64)
                    .map(|value| value as u32),
                total_tokens: response
                    .pointer("/usage/total_tokens")
                    .and_then(Value::as_u64)
                    .map(|value| value as u32),
            },
        },
        runtime: RuntimeClaimDocument {
            runtime_kind: RuntimeKindDocument::HostedModelApi,
            execution_topology: ExecutionTopologyDocument::RemoteProvider,
            replay_strength: ReplayStrengthDocument::RequestResponseBound,
            determinism: DeterminismClaimDocument::BestEffort,
            isolation: IsolationClaimDocument::Shared,
            provider_routing: ProviderRoutingClaimDocument {
                fallbacks_allowed: input.fallbacks_allowed,
                provider_pinned: input.provider_pinned,
                data_collection_policy: DataCollectionPolicyDocument::DeclaredDeny,
            },
        },
        plugin: PluginClaimDocument {
            plugin_id_hash: DigestReference::sha256_hex(plugin_manifest.plugin_id.as_bytes()),
            plugin_version_hash: DigestReference::sha256_hex(plugin_manifest.version.as_bytes()),
            plugin_api_version: PluginApiVersionDocument::V1,
            maintainer_class: MaintainerClassDocument::FirstPartyReference,
            trust_level: PluginTrustLevelDocument::FirstPartyReference,
            normalization: NormalizationClaimDocument {
                input_normalized: true,
                output_normalized: true,
                raw_request_preserved: true,
                raw_response_preserved: true,
                secrets_redacted: true,
            },
            plugin_manifest_hash,
            plugin_id_hint: plugin_manifest.plugin_id.clone(),
        },
    };

    Ok(NormalizedBundle {
        runtime: model.runtime.clone(),
        model,
        plugin_manifest,
        artifacts: vec![
            ArtifactMaterial {
                artifact_type: ArtifactTypeDocument::ModelInput,
                media_type: "application/json".to_string(),
                path: "artifacts/openrouter_request.json".to_string(),
                schema_url: None,
                bytes: request_bytes,
            },
            ArtifactMaterial {
                artifact_type: ArtifactTypeDocument::ModelOutput,
                media_type: "application/json".to_string(),
                path: "artifacts/openrouter_response.json".to_string(),
                schema_url: None,
                bytes: response_bytes,
            },
        ],
    })
}

fn normalize_request(request: &GateRequest) -> Result<NormalizedBundle> {
    let bundle = match request.adapter {
        AdapterName::DeterministicDemo => serde_json::from_value(request.input.clone())
            .map_err(|err| {
                HostError::new("json", format!("invalid deterministic_demo input: {err}"))
            })
            .and_then(deterministic_demo_bundle),
        AdapterName::ReplayFixture => serde_json::from_value(request.input.clone())
            .map_err(|err| HostError::new("json", format!("invalid replay_fixture input: {err}")))
            .and_then(replay_fixture_bundle),
        AdapterName::OpenrouterReference => serde_json::from_value(request.input.clone())
            .map_err(|err| {
                HostError::new("json", format!("invalid openrouter_reference input: {err}"))
            })
            .and_then(openrouter_reference_bundle),
    }?;
    validate_normalized_bundle(request.adapter, &bundle)?;
    Ok(bundle)
}

fn compile_condition(spec: &ConditionSpec, nodes: &mut Vec<ConditionNode>) -> Result<u16> {
    if nodes.len() >= inkreceipts_core::limits::MAX_CONDITIONS {
        return Err(HostError::new(
            "policy",
            "policy exceeds maximum condition count",
        ));
    }

    let index = match spec {
        ConditionSpec::Always => {
            push_condition(nodes, ConditionOp::Always, None, None, ConditionValue::None)
        }
        ConditionSpec::RuntimeKindEquals { value } => push_condition(
            nodes,
            ConditionOp::RuntimeKindEquals,
            None,
            None,
            ConditionValue::RuntimeKind((*value).into()),
        ),
        ConditionSpec::ReplayStrengthAtLeast { value } => push_condition(
            nodes,
            ConditionOp::ReplayStrengthAtLeast,
            None,
            None,
            ConditionValue::ReplayStrength((*value).into()),
        ),
        ConditionSpec::ModelClassEquals { value } => push_condition(
            nodes,
            ConditionOp::ModelClassEquals,
            None,
            None,
            ConditionValue::ModelClass((*value).into()),
        ),
        ConditionSpec::OutputSchemaEquals { value } => push_condition(
            nodes,
            ConditionOp::OutputSchemaEquals,
            None,
            None,
            ConditionValue::Digest(value.to_core()?),
        ),
        ConditionSpec::RequiresHumanReview => push_condition(
            nodes,
            ConditionOp::RequiresHumanReview,
            None,
            None,
            ConditionValue::None,
        ),
        ConditionSpec::ControlPresent { value } => push_condition(
            nodes,
            ConditionOp::ControlPresent,
            None,
            None,
            ConditionValue::ControlType((*value).into()),
        ),
        ConditionSpec::ControlAbsent { value } => push_condition(
            nodes,
            ConditionOp::ControlAbsent,
            None,
            None,
            ConditionValue::ControlType((*value).into()),
        ),
        ConditionSpec::ProviderFallbacksAllowed { value } => push_condition(
            nodes,
            ConditionOp::ProviderFallbacksAllowed,
            None,
            None,
            ConditionValue::Bool(*value),
        ),
        ConditionSpec::LocalFilesHashed { value } => push_condition(
            nodes,
            ConditionOp::LocalFilesHashed,
            None,
            None,
            ConditionValue::Bool(*value),
        ),
        ConditionSpec::PluginTrustLevelAtLeast { value } => push_condition(
            nodes,
            ConditionOp::PluginTrustLevelAtLeast,
            None,
            None,
            ConditionValue::PluginTrustLevel((*value).into()),
        ),
        ConditionSpec::And { left, right } => {
            let left_index = compile_condition(left, nodes)?;
            let right_index = compile_condition(right, nodes)?;
            push_condition(
                nodes,
                ConditionOp::And,
                Some(left_index),
                Some(right_index),
                ConditionValue::None,
            )
        }
        ConditionSpec::Or { left, right } => {
            let left_index = compile_condition(left, nodes)?;
            let right_index = compile_condition(right, nodes)?;
            push_condition(
                nodes,
                ConditionOp::Or,
                Some(left_index),
                Some(right_index),
                ConditionValue::None,
            )
        }
        ConditionSpec::Not { inner } => {
            let inner_index = compile_condition(inner, nodes)?;
            push_condition(
                nodes,
                ConditionOp::Not,
                Some(inner_index),
                None,
                ConditionValue::None,
            )
        }
    };
    Ok(index)
}

fn push_condition(
    nodes: &mut Vec<ConditionNode>,
    op: ConditionOp,
    left: Option<u16>,
    right: Option<u16>,
    value: ConditionValue,
) -> u16 {
    let index = nodes.len() as u16;
    nodes.push(ConditionNode {
        op,
        left,
        right,
        value,
    });
    index
}

fn compile_policy(policy: &PolicyDocument) -> Result<(CompiledPolicyBundle, Vec<u16>)> {
    let mut sorted_rules = policy.rules.clone();
    sorted_rules.sort_by_key(|rule| rule.priority);
    let mut nodes = Vec::new();
    let mut roots = Vec::with_capacity(sorted_rules.len());
    for rule in &sorted_rules {
        roots.push(compile_condition(&rule.condition, &mut nodes)?);
    }
    Ok((
        CompiledPolicyBundle {
            sorted_rules,
            conditions: nodes,
        },
        roots,
    ))
}

fn manifest_hash_input(action_id: &str, artifacts: &[ArtifactDocument]) -> Value {
    json!({
        "action_id": action_id,
        "artifacts": artifacts,
    })
}

fn validate_manifest_document(manifest: &ManifestDocument) -> Result<()> {
    let expected_hash = digest_reference_json(&manifest_hash_input(
        &manifest.action_id,
        &manifest.artifacts,
    ))?;
    if expected_hash.digest != manifest.manifest_hash.digest
        || expected_hash.algorithm != manifest.manifest_hash.algorithm
    {
        return Err(HostError::new(
            "manifest",
            "manifest hash does not match the canonical action/artifact binding",
        ));
    }

    let mut core_artifacts = Vec::with_capacity(manifest.artifacts.len());
    for artifact in &manifest.artifacts {
        let media_type = MediaType::new(bounded(
            &artifact.media_type,
            "manifest.artifact.media_type",
        )?)
        .map_err(|err| HostError::new("manifest", err.context))?;
        core_artifacts.push(
            ArtifactRef::new(
                artifact.artifact_type.into(),
                media_type,
                artifact.path_hash.to_core()?,
                artifact.size_bytes,
                artifact.content_hash.to_core()?,
                optional_digest_to_core(&artifact.schema_hash)?,
                bounded(&artifact.path_hint, "manifest.artifact.path_hint")?,
            )
            .map_err(|err| HostError::new("manifest", err.context))?,
        );
    }

    ManifestBinding::new(
        bounded(&manifest.action_id, "manifest.action_id")?,
        manifest.manifest_hash.to_core()?,
        core_artifacts.as_slice(),
    )
    .map_err(|err| HostError::new("manifest", err.context))?;
    Ok(())
}

fn materialize_manifest(
    action_id: &str,
    policy: &PolicyDocument,
    plugin_manifest: &PluginManifestDocument,
    bundle: &NormalizedBundle,
    controls: &[ControlObservationDocument],
    out_dir: Option<&Path>,
) -> Result<(ManifestDocument, Vec<String>)> {
    let mut written = Vec::new();
    let mut materials = bundle.artifacts.clone();
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Policy,
        media_type: "application/json".to_string(),
        path: "artifacts/policy.json".to_string(),
        schema_url: Some(POLICY_SCHEMA.to_string()),
        bytes: serde_json::to_vec(policy)
            .map_err(|err| HostError::new("json", format!("policy serialization failed: {err}")))?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Other,
        media_type: "application/json".to_string(),
        path: "artifacts/plugin_manifest.json".to_string(),
        schema_url: Some(PLUGIN_MANIFEST_SCHEMA.to_string()),
        bytes: serde_json::to_vec(plugin_manifest).map_err(|err| {
            HostError::new(
                "json",
                format!("plugin manifest serialization failed: {err}"),
            )
        })?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Other,
        media_type: "application/json".to_string(),
        path: "artifacts/model_identity.json".to_string(),
        schema_url: None,
        bytes: serde_json::to_vec(&bundle.model.identity).map_err(|err| {
            HostError::new(
                "json",
                format!("model identity serialization failed: {err}"),
            )
        })?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Other,
        media_type: "application/json".to_string(),
        path: "artifacts/model_invocation.json".to_string(),
        schema_url: None,
        bytes: serde_json::to_vec(&bundle.model.invocation).map_err(|err| {
            HostError::new(
                "json",
                format!("model invocation serialization failed: {err}"),
            )
        })?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Other,
        media_type: "application/json".to_string(),
        path: "artifacts/model_observation.json".to_string(),
        schema_url: None,
        bytes: serde_json::to_vec(&bundle.model.observation).map_err(|err| {
            HostError::new(
                "json",
                format!("model observation serialization failed: {err}"),
            )
        })?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Other,
        media_type: "application/json".to_string(),
        path: "artifacts/runtime_claim.json".to_string(),
        schema_url: None,
        bytes: serde_json::to_vec(&bundle.runtime).map_err(|err| {
            HostError::new("json", format!("runtime claim serialization failed: {err}"))
        })?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::Other,
        media_type: "application/json".to_string(),
        path: "artifacts/plugin_claim.json".to_string(),
        schema_url: None,
        bytes: serde_json::to_vec(&bundle.model.plugin).map_err(|err| {
            HostError::new("json", format!("plugin claim serialization failed: {err}"))
        })?,
    });
    materials.push(ArtifactMaterial {
        artifact_type: ArtifactTypeDocument::ControlEvidence,
        media_type: "application/json".to_string(),
        path: "artifacts/control_observations.json".to_string(),
        schema_url: None,
        bytes: serde_json::to_vec(controls).map_err(|err| {
            HostError::new("json", format!("control serialization failed: {err}"))
        })?,
    });

    if materials.len() > MAX_ARTIFACTS {
        return Err(HostError::new(
            "manifest",
            "artifact count exceeds core limits",
        ));
    }

    let mut artifacts = Vec::with_capacity(materials.len());
    for material in materials {
        if let Some(dir) = out_dir {
            let target = safe_join(dir, &material.path)?;
            if let Some(parent) = target.parent() {
                fs::create_dir_all(parent).map_err(|err| {
                    HostError::new(
                        "io",
                        format!("failed to create {}: {err}", parent.display()),
                    )
                })?;
            }
            fs::write(&target, &material.bytes).map_err(|err| {
                HostError::new("io", format!("failed to write {}: {err}", target.display()))
            })?;
            written.push(target.display().to_string());
        }
        artifacts.push(ArtifactDocument {
            artifact_type: material.artifact_type,
            media_type: material.media_type,
            path: material.path.clone(),
            path_hash: DigestReference::sha256_hex(material.path.as_bytes()),
            size_bytes: material.bytes.len() as u64,
            content_hash: DigestReference::sha256_hex(&material.bytes),
            schema_hash: material
                .schema_url
                .as_ref()
                .map(|schema| DigestReference::sha256_hex(schema.as_bytes())),
            path_hint: material.path,
        });
    }

    let manifest_hash = digest_reference_json(&manifest_hash_input(action_id, &artifacts))?;
    let manifest = ManifestDocument {
        kind: MANIFEST_KIND.to_string(),
        schema: MANIFEST_SCHEMA.to_string(),
        schema_version: "2.0.0".to_string(),
        action_id: action_id.to_string(),
        manifest_hash,
        artifacts,
    };
    validate_manifest_document(&manifest)?;
    Ok((manifest, written))
}

fn to_core_runtime(runtime: &RuntimeClaimDocument) -> RuntimeClaim {
    RuntimeClaim {
        runtime_kind: runtime.runtime_kind.into(),
        execution_topology: runtime.execution_topology.into(),
        replay_strength: runtime.replay_strength.into(),
        determinism: runtime.determinism.into(),
        isolation: runtime.isolation.into(),
        provider_routing: ProviderRoutingClaim {
            fallbacks_allowed: runtime.provider_routing.fallbacks_allowed,
            provider_pinned: runtime.provider_routing.provider_pinned,
            data_collection_policy: runtime.provider_routing.data_collection_policy.into(),
        },
    }
}

fn optional_digest_to_core(value: &Option<DigestReference>) -> Result<Option<Sha256Digest>> {
    value.as_ref().map(DigestReference::to_core).transpose()
}

fn to_core_model<'a>(model: &'a ModelWaistDocument) -> Result<ModelWaist<'a>> {
    let identity_evidence = match &model.identity.identity_evidence {
        IdentityEvidenceDocument::Declared => IdentityEvidence::Declared,
        IdentityEvidenceDocument::ProviderDeclared {
            provider_model_id_hash,
        } => IdentityEvidence::ProviderDeclared {
            provider_model_id_hash: provider_model_id_hash.to_core()?,
        },
        IdentityEvidenceDocument::LocalFilesHashed {
            weights_hash,
            tokenizer_hash,
            config_hash,
        } => IdentityEvidence::LocalFilesHashed {
            weights_hash: weights_hash.to_core()?,
            tokenizer_hash: optional_digest_to_core(tokenizer_hash)?,
            config_hash: optional_digest_to_core(config_hash)?,
        },
        IdentityEvidenceDocument::ContainerHashed { image_hash } => {
            IdentityEvidence::ContainerHashed {
                image_hash: image_hash.to_core()?,
            }
        }
    };

    let requested_output = match model.invocation.requested_output.kind {
        RequestedOutputKindDocument::FreeText => RequestedOutput::FreeText,
        RequestedOutputKindDocument::JsonSchema => RequestedOutput::JsonSchema {
            schema_hash: model
                .invocation
                .requested_output
                .schema_hash
                .as_ref()
                .ok_or_else(|| {
                    HostError::new(
                        "schema",
                        "json_schema requested_output requires schema_hash",
                    )
                })?
                .to_core()?,
        },
        RequestedOutputKindDocument::ToolCall => RequestedOutput::ToolCall {
            tool_spec_hash: model
                .invocation
                .requested_output
                .tool_spec_hash
                .as_ref()
                .ok_or_else(|| {
                    HostError::new(
                        "schema",
                        "tool_call requested_output requires tool_spec_hash",
                    )
                })?
                .to_core()?,
        },
    };

    let core_model = ModelWaist {
        identity: ModelIdentityClaim {
            model_class: model.identity.model_class.into(),
            model_ref_hash: model.identity.model_ref_hash.to_core()?,
            model_slug: bounded(&model.identity.model_slug, "model.identity.model_slug")?,
            identity_evidence,
        },
        invocation: ModelInvocationClaim {
            action_hash: model.invocation.action_hash.to_core()?,
            messages_hash: model.invocation.messages_hash.to_core()?,
            system_prompt_hash: optional_digest_to_core(&model.invocation.system_prompt_hash)?,
            tool_spec_hash: optional_digest_to_core(&model.invocation.tool_spec_hash)?,
            response_schema_hash: optional_digest_to_core(&model.invocation.response_schema_hash)?,
            parameters_hash: model.invocation.parameters_hash.to_core()?,
            requested_output,
        },
        observation: ModelObservationClaim {
            output_text_hash: optional_digest_to_core(&model.observation.output_text_hash)?,
            structured_output_hash: optional_digest_to_core(
                &model.observation.structured_output_hash,
            )?,
            provider_metadata_hash: optional_digest_to_core(
                &model.observation.provider_metadata_hash,
            )?,
            finish_reason: model.observation.finish_reason.into(),
            usage: TokenUsage {
                input_tokens: model.observation.usage.input_tokens,
                output_tokens: model.observation.usage.output_tokens,
                total_tokens: model.observation.usage.total_tokens,
            },
        },
        runtime: to_core_runtime(&model.runtime),
        plugin: PluginClaim {
            plugin_id_hash: model.plugin.plugin_id_hash.to_core()?,
            plugin_version_hash: model.plugin.plugin_version_hash.to_core()?,
            plugin_api_version: model.plugin.plugin_api_version.into(),
            maintainer_class: model.plugin.maintainer_class.into(),
            trust_level: model.plugin.trust_level.into(),
            normalization: NormalizationClaim {
                input_normalized: model.plugin.normalization.input_normalized,
                output_normalized: model.plugin.normalization.output_normalized,
                raw_request_preserved: model.plugin.normalization.raw_request_preserved,
                raw_response_preserved: model.plugin.normalization.raw_response_preserved,
                secrets_redacted: model.plugin.normalization.secrets_redacted,
            },
            plugin_manifest_hash: model.plugin.plugin_manifest_hash.to_core()?,
            plugin_id_hint: bounded(&model.plugin.plugin_id_hint, "model.plugin.plugin_id_hint")?,
        },
    };
    core_model
        .validate()
        .map_err(|err| HostError::new("model", err.context))?;
    Ok(core_model)
}

fn plugin_manifest_matches(
    actual: &PluginManifestDocument,
    expected: &PluginManifestDocument,
) -> bool {
    actual.kind == expected.kind
        && actual.schema == expected.schema
        && actual.schema_version == expected.schema_version
        && actual.plugin_id == expected.plugin_id
        && actual.version == expected.version
        && actual.plugin_api_version == expected.plugin_api_version
        && actual.maintainer_class == expected.maintainer_class
        && actual.trust_level == expected.trust_level
        && actual.loading_mode == expected.loading_mode
        && actual.future_abi == expected.future_abi
        && actual.description == expected.description
}

fn has_reference_normalization(normalization: &NormalizationClaim) -> bool {
    normalization.input_normalized
        && normalization.output_normalized
        && normalization.raw_request_preserved
        && normalization.raw_response_preserved
        && normalization.secrets_redacted
}

fn validate_builtin_plugin_profile(
    adapter: AdapterName,
    bundle: &NormalizedBundle,
    core_model: &ModelWaist<'_>,
) -> Result<()> {
    let expected_manifest = plugin_manifest_for(adapter);
    if !plugin_manifest_matches(&bundle.plugin_manifest, &expected_manifest) {
        return Err(HostError::new(
            "model",
            "normalized bundle plugin manifest does not match the built-in reference manifest",
        ));
    }

    if core_model.plugin.plugin_id_hash != digest_from_text(&bundle.plugin_manifest.plugin_id) {
        return Err(HostError::new(
            "model",
            "normalized bundle plugin_id_hash does not match the built-in plugin manifest",
        ));
    }
    if core_model.plugin.plugin_version_hash != digest_from_text(&bundle.plugin_manifest.version) {
        return Err(HostError::new(
            "model",
            "normalized bundle plugin_version_hash does not match the built-in plugin manifest",
        ));
    }
    if core_model.plugin.plugin_manifest_hash != digest_json(&bundle.plugin_manifest)? {
        return Err(HostError::new(
            "model",
            "normalized bundle plugin_manifest_hash does not match the built-in plugin manifest",
        ));
    }
    if core_model.plugin.plugin_id_hint.as_bytes() != bundle.plugin_manifest.plugin_id.as_bytes() {
        return Err(HostError::new(
            "model",
            "normalized bundle plugin_id_hint must match the built-in plugin manifest id",
        ));
    }
    if core_model.plugin.plugin_api_version != PluginApiVersion::V1
        || core_model.plugin.maintainer_class != MaintainerClass::FirstPartyReference
        || core_model.plugin.trust_level != PluginTrustLevel::FirstPartyReference
        || !has_reference_normalization(&core_model.plugin.normalization)
    {
        return Err(HostError::new(
            "model",
            "normalized bundle plugin claim does not match the built-in reference profile",
        ));
    }

    Ok(())
}

fn validate_deterministic_demo_profile(
    bundle: &NormalizedBundle,
    core_model: &ModelWaist<'_>,
    core_runtime: &RuntimeClaim,
) -> Result<()> {
    validate_builtin_plugin_profile(AdapterName::DeterministicDemo, bundle, core_model)?;

    if core_model.identity.model_class != ModelClass::DeterministicDemo
        || !matches!(
            core_model.identity.identity_evidence,
            IdentityEvidence::Declared
        )
        || core_model.identity.model_slug.as_bytes() != b"builtin.deterministic_demo"
    {
        return Err(HostError::new(
            "model",
            "deterministic_demo adapter must emit the deterministic demo identity profile",
        ));
    }
    if core_runtime.runtime_kind != RuntimeKind::DeterministicDemo
        || core_runtime.execution_topology != ExecutionTopology::RuleBasedLocal
        || core_runtime.replay_strength != ReplayStrength::FullyReplayable
        || core_runtime.determinism != DeterminismClaim::DeterministicReplay
        || core_runtime.isolation != IsolationClaim::DedicatedProcess
        || core_runtime.provider_routing.fallbacks_allowed
        || !core_runtime.provider_routing.provider_pinned
        || core_runtime.provider_routing.data_collection_policy
            != DataCollectionPolicy::DeclaredDeny
    {
        return Err(HostError::new(
            "model",
            "deterministic_demo adapter must emit the deterministic demo runtime profile",
        ));
    }

    Ok(())
}

fn validate_openrouter_reference_profile(
    bundle: &NormalizedBundle,
    core_model: &ModelWaist<'_>,
    core_runtime: &RuntimeClaim,
) -> Result<()> {
    validate_builtin_plugin_profile(AdapterName::OpenrouterReference, bundle, core_model)?;

    if core_model.identity.model_class != ModelClass::HostedApi
        || !matches!(
            core_model.identity.identity_evidence,
            IdentityEvidence::ProviderDeclared { .. }
        )
    {
        return Err(HostError::new(
            "model",
            "openrouter_reference adapter must emit the hosted api identity profile",
        ));
    }
    if core_runtime.runtime_kind != RuntimeKind::HostedModelApi
        || core_runtime.execution_topology != ExecutionTopology::RemoteProvider
        || core_runtime.replay_strength != ReplayStrength::RequestResponseBound
        || core_runtime.determinism != DeterminismClaim::BestEffort
        || core_runtime.isolation != IsolationClaim::Shared
        || core_runtime.provider_routing.data_collection_policy
            != DataCollectionPolicy::DeclaredDeny
    {
        return Err(HostError::new(
            "model",
            "openrouter_reference adapter must emit the hosted api runtime profile",
        ));
    }

    Ok(())
}

fn validate_normalized_bundle(adapter: AdapterName, bundle: &NormalizedBundle) -> Result<()> {
    if bundle.artifacts.len() > MAX_ARTIFACTS {
        return Err(HostError::new(
            "manifest",
            "normalized bundle artifact count exceeds core limits",
        ));
    }
    for artifact in &bundle.artifacts {
        let media_type = bounded(&artifact.media_type, "normalized.artifact.media_type")
            .map_err(|err| HostError::new("manifest", err.message))?;
        MediaType::new(media_type).map_err(|err| HostError::new("manifest", err.context))?;
        let _ = bounded::<MAX_PATH_HINT_LEN>(&artifact.path, "normalized.artifact.path")
            .map_err(|err| HostError::new("manifest", err.message))?;
    }

    let core_model = to_core_model(&bundle.model)?;
    let core_runtime = to_core_runtime(&bundle.runtime);
    core_runtime
        .validate()
        .map_err(|err| HostError::new("model", err.context))?;
    if core_runtime != core_model.runtime {
        return Err(HostError::new(
            "model",
            "normalized bundle runtime must match model.runtime",
        ));
    }

    match adapter {
        AdapterName::DeterministicDemo => {
            validate_deterministic_demo_profile(bundle, &core_model, &core_runtime)?
        }
        AdapterName::ReplayFixture => {}
        AdapterName::OpenrouterReference => {
            validate_openrouter_reference_profile(bundle, &core_model, &core_runtime)?
        }
    }

    Ok(())
}

fn to_core_controls(controls: &[ControlObservationDocument]) -> Result<Vec<ControlObservation>> {
    controls
        .iter()
        .map(|control| {
            Ok(ControlObservation {
                control_type: control.control_type.into(),
                action_hash: control.action_hash.to_core()?,
                status: control.status.into(),
                actor_hash: control.actor_hash.to_core()?,
                observed_at: control.observed_at.into_core()?,
                evidence_hash: optional_digest_to_core(&control.evidence_hash)?,
            })
        })
        .collect()
}

fn evaluate_policy_document(
    policy: &PolicyDocument,
    bundle: &NormalizedBundle,
    controls: &[ControlObservationDocument],
    requires_human_review: bool,
) -> Result<(DecisionDocument, Vec<String>)> {
    let (compiled_bundle, roots) = compile_policy(policy)?;
    let mut rules = Vec::new();
    for (rule, root) in compiled_bundle
        .sorted_rules
        .iter()
        .zip(roots.iter().copied())
    {
        rules.push(CompiledRule {
            rule_id_hash: digest_from_text(&rule.id),
            priority: rule.priority,
            root,
            effect: rule_effect(rule.effect),
            reason_code: bounded(&rule.reason_code, "policy.reason_code")?,
        });
    }
    let core_policy = CompiledPolicy::new(
        bounded(&policy.id, "policy.id")?,
        bounded(&policy.version, "policy.version")?,
        digest_json(policy)?,
        rules.as_slice(),
        compiled_bundle.conditions.as_slice(),
        policy.default_decision.into(),
    )
    .map_err(|err| HostError::new("policy", err.context))?;
    let core_model = to_core_model(&bundle.model)?;
    let core_runtime = to_core_runtime(&bundle.runtime);
    let control_values = to_core_controls(controls)?;
    let control_set = ControlSet {
        observations: control_values.as_slice(),
    };
    let mut reason_slots = vec![&b""[..]; MAX_REASONS];
    let mut out = EvaluationOut {
        decision: policy.default_decision.into(),
        reasons: ReasonWriter::new(reason_slots.as_mut_slice()),
    };
    evaluate_policy(
        PolicyInput {
            runtime: &core_runtime,
            model: &core_model,
            controls: &control_set,
            requires_human_review,
        },
        core_policy,
        &mut out,
    )
    .map_err(|err| HostError::new("policy", err.context))?;
    let reasons = out
        .reasons
        .as_slice()
        .iter()
        .map(|bytes| {
            String::from_utf8(bytes.to_vec())
                .map_err(|err| HostError::new("policy", format!("invalid utf-8 reason: {err}")))
        })
        .collect::<Result<Vec<_>>>()?;
    Ok((out.decision.into(), reasons))
}

struct SignReceiptInput<'a> {
    receipt_id: &'a str,
    receipt_profile: &'a str,
    action_id: &'a str,
    issuer_organization_id: Option<&'a str>,
    manifest: &'a ManifestDocument,
    policy: &'a PolicyDocument,
    bundle: &'a NormalizedBundle,
    decision: DecisionDocument,
    reasons: &'a [String],
    evidence_summary_hash: &'a DigestReference,
    controls_summary_hash: &'a DigestReference,
}

fn sign_receipt(input: SignReceiptInput<'_>) -> Result<ReceiptDocument> {
    let issued_at = TimestampDocument::now()?;
    let signing_key = dev_signing_key();
    let public_key = URL_SAFE_NO_PAD.encode(signing_key.verifying_key().as_bytes());
    let issuer = IssuerDocument {
        key_id: DEFAULT_KEY_ID.to_string(),
        organization_id: input
            .issuer_organization_id
            .map(ToString::to_string)
            .or_else(|| Some(DEFAULT_ORG.to_string())),
        public_key,
        trust_tier: "development".to_string(),
    };
    let policy_hash = digest_reference_json(input.policy)?;
    let core_model = to_core_model(&input.bundle.model)?;
    let core_runtime = to_core_runtime(&input.bundle.runtime);
    let reason_bounds = input
        .reasons
        .iter()
        .map(|reason| bounded(reason, "receipt.reason"))
        .collect::<Result<Vec<_>>>()?;
    let payload = build_receipt_payload(ReceiptInput {
        payload: ReceiptPayload {
            schema_version: ReceiptSchemaVersion::V1,
            receipt_id: bounded(input.receipt_id, "receipt.receipt_id")?,
            receipt_profile: bounded(input.receipt_profile, "receipt.receipt_profile")?,
            action_id: bounded(input.action_id, "receipt.action_id")?,
            issued_at: issued_at.into_core()?,
            issuer: IssuerClaim {
                issuer_key_id: bounded(DEFAULT_KEY_ID, "issuer.key_id")?,
                issuer_org_id: issuer
                    .organization_id
                    .as_deref()
                    .map(|value| bounded(value, "issuer.organization_id"))
                    .transpose()?,
            },
            manifest_hash: input.manifest.manifest_hash.to_core()?,
            policy: PolicyBinding {
                policy_id: bounded(&input.policy.id, "policy.id")?,
                policy_version: bounded(&input.policy.version, "policy.version")?,
                policy_hash: policy_hash.to_core()?,
            },
            runtime: core_runtime,
            model: core_model,
            decision: input.decision.into(),
            reasons: ReasonList::new(reason_bounds.as_slice())
                .map_err(|err| HostError::new("receipt", err.context))?,
            evidence_summary_hash: input.evidence_summary_hash.to_core()?,
            controls_summary_hash: input.controls_summary_hash.to_core()?,
        },
    })
    .map_err(|err| HostError::new("receipt", err.context))?;
    let payload_hash =
        receipt_signing_digest(&payload).map_err(|err| HostError::new("receipt", err.context))?;
    let signature = signing_key.sign(payload_hash.as_bytes());
    Ok(ReceiptDocument {
        kind: RECEIPT_KIND.to_string(),
        schema: RECEIPT_SCHEMA.to_string(),
        schema_version: "2.0.0".to_string(),
        receipt_id: input.receipt_id.to_string(),
        receipt_profile: input.receipt_profile.to_string(),
        action_id: input.action_id.to_string(),
        issued_at,
        issuer,
        manifest_hash: input.manifest.manifest_hash.clone(),
        policy: PolicyBindingDocument {
            id: input.policy.id.clone(),
            version: input.policy.version.clone(),
            policy_hash,
        },
        runtime: input.bundle.runtime.clone(),
        model: input.bundle.model.clone(),
        decision: input.decision,
        reasons: input.reasons.to_vec(),
        evidence_summary_hash: input.evidence_summary_hash.clone(),
        controls_summary_hash: input.controls_summary_hash.clone(),
        signing: SigningDocument {
            canonicalization: SIGNING_CANONICALIZATION.to_string(),
            payload_hash: DigestReference::from_core(payload_hash),
            algorithm: SIGNATURE_ALGORITHM.to_string(),
            key_id: DEFAULT_KEY_ID.to_string(),
            signature: URL_SAFE_NO_PAD.encode(signature.to_bytes()),
        },
    })
}

pub fn verify_document(receipt: &ReceiptDocument) -> Result<VerificationReport> {
    let reason_bounds = receipt
        .reasons
        .iter()
        .map(|reason| bounded(reason, "receipt.reason"))
        .collect::<Result<Vec<_>>>()?;
    let payload = build_receipt_payload(ReceiptInput {
        payload: ReceiptPayload {
            schema_version: ReceiptSchemaVersion::V1,
            receipt_id: bounded(&receipt.receipt_id, "receipt.receipt_id")?,
            receipt_profile: bounded(&receipt.receipt_profile, "receipt.receipt_profile")?,
            action_id: bounded(&receipt.action_id, "receipt.action_id")?,
            issued_at: receipt.issued_at.into_core()?,
            issuer: IssuerClaim {
                issuer_key_id: bounded(&receipt.issuer.key_id, "issuer.key_id")?,
                issuer_org_id: receipt
                    .issuer
                    .organization_id
                    .as_deref()
                    .map(|value| bounded(value, "issuer.organization_id"))
                    .transpose()?,
            },
            manifest_hash: receipt.manifest_hash.to_core()?,
            policy: PolicyBinding {
                policy_id: bounded(&receipt.policy.id, "policy.id")?,
                policy_version: bounded(&receipt.policy.version, "policy.version")?,
                policy_hash: receipt.policy.policy_hash.to_core()?,
            },
            runtime: to_core_runtime(&receipt.runtime),
            model: to_core_model(&receipt.model)?,
            decision: receipt.decision.into(),
            reasons: ReasonList::new(reason_bounds.as_slice())
                .map_err(|err| HostError::new("receipt", err.context))?,
            evidence_summary_hash: receipt.evidence_summary_hash.to_core()?,
            controls_summary_hash: receipt.controls_summary_hash.to_core()?,
        },
    })
    .map_err(|err| HostError::new("receipt", err.context))?;
    let payload_hash =
        receipt_signing_digest(&payload).map_err(|err| HostError::new("receipt", err.context))?;
    let payload_hash_matches = receipt.signing.payload_hash.to_core()? == payload_hash;
    let issuer_trusted = receipt.issuer.key_id == DEFAULT_KEY_ID
        && receipt.issuer.public_key == dev_public_key_base64();
    let public_key_bytes = match URL_SAFE_NO_PAD.decode(receipt.issuer.public_key.as_bytes()) {
        Ok(bytes) if bytes.len() == 32 => bytes,
        Ok(_) => {
            return Ok(VerificationReport {
                report_version: "2.0.0".to_string(),
                receipt_id: receipt.receipt_id.clone(),
                status: DecisionDocument::Fail,
                decision: receipt.decision,
                signature_valid: false,
                issuer_trusted,
                payload_hash_matches,
                reasons: receipt.reasons.clone(),
                findings: vec![VerificationFinding {
                    severity: "fail".to_string(),
                    code: "PUBLIC_KEY_INVALID".to_string(),
                    message: "issuer public key must decode to 32 bytes".to_string(),
                }],
            });
        }
        Err(err) => {
            return Ok(VerificationReport {
                report_version: "2.0.0".to_string(),
                receipt_id: receipt.receipt_id.clone(),
                status: DecisionDocument::Fail,
                decision: receipt.decision,
                signature_valid: false,
                issuer_trusted,
                payload_hash_matches,
                reasons: receipt.reasons.clone(),
                findings: vec![VerificationFinding {
                    severity: "fail".to_string(),
                    code: "PUBLIC_KEY_INVALID".to_string(),
                    message: format!("invalid issuer public key: {err}"),
                }],
            });
        }
    };
    let mut public_key_array = [0u8; 32];
    public_key_array.copy_from_slice(&public_key_bytes);
    let signature_bytes = match URL_SAFE_NO_PAD.decode(receipt.signing.signature.as_bytes()) {
        Ok(bytes) if bytes.len() == 64 => bytes,
        Ok(_) => {
            return Ok(VerificationReport {
                report_version: "2.0.0".to_string(),
                receipt_id: receipt.receipt_id.clone(),
                status: DecisionDocument::Fail,
                decision: receipt.decision,
                signature_valid: false,
                issuer_trusted,
                payload_hash_matches,
                reasons: receipt.reasons.clone(),
                findings: vec![VerificationFinding {
                    severity: "fail".to_string(),
                    code: "SIGNATURE_INVALID".to_string(),
                    message: "signature must decode to 64 bytes".to_string(),
                }],
            });
        }
        Err(err) => {
            return Ok(VerificationReport {
                report_version: "2.0.0".to_string(),
                receipt_id: receipt.receipt_id.clone(),
                status: DecisionDocument::Fail,
                decision: receipt.decision,
                signature_valid: false,
                issuer_trusted,
                payload_hash_matches,
                reasons: receipt.reasons.clone(),
                findings: vec![VerificationFinding {
                    severity: "fail".to_string(),
                    code: "SIGNATURE_INVALID".to_string(),
                    message: format!("invalid signature: {err}"),
                }],
            });
        }
    };
    let mut signature_array = [0u8; 64];
    signature_array.copy_from_slice(&signature_bytes);

    let mut reason_slots = vec![&b""[..]; MAX_REASONS];
    let mut out = VerificationOut {
        decision: Decision::Fail,
        reasons: ReasonWriter::new(reason_slots.as_mut_slice()),
        signature_valid: false,
        issuer_trusted: false,
    };
    let verification_result = verify_receipt(
        &payload,
        Ed25519Signature(signature_array),
        TrustedIssuer::new(
            bounded(&receipt.issuer.key_id, "issuer.key_id")?,
            Ed25519PublicKey(public_key_array),
        )
        .map_err(|err| HostError::new("verify", err.context))?,
        &mut out,
    );

    let signature_valid = verification_result.is_ok() && out.signature_valid;
    let status = if signature_valid && payload_hash_matches {
        DecisionDocument::Pass
    } else {
        DecisionDocument::Fail
    };
    let mut findings = Vec::new();
    if signature_valid {
        findings.push(VerificationFinding {
            severity: "pass".to_string(),
            code: "SIGNATURE_VALID".to_string(),
            message: "Receipt signature verified against the bounded transcript.".to_string(),
        });
    } else if let Err(err) = verification_result {
        findings.push(VerificationFinding {
            severity: "fail".to_string(),
            code: "SIGNATURE_INVALID".to_string(),
            message: err.context.to_string(),
        });
    }
    if !payload_hash_matches {
        findings.push(VerificationFinding {
            severity: "fail".to_string(),
            code: "PAYLOAD_HASH_MISMATCH".to_string(),
            message:
                "Stored receipt payload hash does not match the recomputed core transcript hash."
                    .to_string(),
        });
    }
    if !issuer_trusted {
        findings.push(VerificationFinding {
            severity: "warn".to_string(),
            code: "ISSUER_NOT_IN_REFERENCE_TRUST_SET".to_string(),
            message: "Issuer key is valid for the receipt but not one of the built-in reference trust anchors.".to_string(),
        });
    }
    Ok(VerificationReport {
        report_version: "2.0.0".to_string(),
        receipt_id: receipt.receipt_id.clone(),
        status,
        decision: receipt.decision,
        signature_valid,
        issuer_trusted,
        payload_hash_matches,
        reasons: receipt.reasons.clone(),
        findings,
    })
}

pub fn compare_documents(
    left: &ReceiptDocument,
    right: &ReceiptDocument,
) -> Result<ComparisonReport> {
    let _ = verify_document(left)?;
    let _ = verify_document(right)?;
    let left_summary = VerifiedReceiptSummary::new(
        left.action_id.as_bytes(),
        left.manifest_hash.to_core()?,
        left.policy.policy_hash.to_core()?,
        left.model.identity.model_ref_hash.to_core()?,
        left.decision.into(),
    )
    .map_err(|err| HostError::new("compare", err.context))?;
    let right_summary = VerifiedReceiptSummary::new(
        right.action_id.as_bytes(),
        right.manifest_hash.to_core()?,
        right.policy.policy_hash.to_core()?,
        right.model.identity.model_ref_hash.to_core()?,
        right.decision.into(),
    )
    .map_err(|err| HostError::new("compare", err.context))?;
    let mut out = ComparisonOut::default();
    compare_receipts(left_summary, right_summary, &mut out)
        .map_err(|err| HostError::new("compare", err.context))?;
    Ok(ComparisonReport {
        comparable: out.comparable,
        same_action: out.same_action,
        same_manifest: out.same_manifest,
        same_policy: out.same_policy,
        same_model: out.same_model,
        same_decision: out.same_decision,
    })
}

pub fn gate_request(request: GateRequest, out_dir: Option<&Path>) -> Result<GateResult> {
    let normalized = normalize_request(&request)?;
    let policy = request
        .policy
        .unwrap_or_else(|| default_policy_for(request.adapter));
    let action_id = match request.action_id {
        Some(value) => value,
        None => default_action_id()?,
    };
    let receipt_id = match request.receipt_id {
        Some(value) => value,
        None => default_receipt_id()?,
    };
    let receipt_profile = request
        .receipt_profile
        .unwrap_or_else(|| DEFAULT_PROFILE.to_string());
    let (manifest, written_paths) = materialize_manifest(
        &action_id,
        &policy,
        &normalized.plugin_manifest,
        &normalized,
        &request.controls,
        out_dir,
    )?;
    let evidence_summary_hash = digest_reference_json(&normalized.model)?;
    let controls_summary_hash = digest_reference_json(&request.controls)?;
    let (decision, reasons) = evaluate_policy_document(
        &policy,
        &normalized,
        &request.controls,
        request.requires_human_review,
    )?;
    let receipt = sign_receipt(SignReceiptInput {
        receipt_id: &receipt_id,
        receipt_profile: &receipt_profile,
        action_id: &action_id,
        issuer_organization_id: request.issuer_organization_id.as_deref(),
        manifest: &manifest,
        policy: &policy,
        bundle: &normalized,
        decision,
        reasons: &reasons,
        evidence_summary_hash: &evidence_summary_hash,
        controls_summary_hash: &controls_summary_hash,
    })?;
    if let Some(dir) = out_dir {
        let manifest_path = safe_join(dir, "ink_manifest.v2.json")?;
        fs::write(&manifest_path, render_json(&manifest)?).map_err(|err| {
            HostError::new(
                "io",
                format!("failed to write {}: {err}", manifest_path.display()),
            )
        })?;
        let receipt_path = safe_join(dir, "ink_receipt.v2.json")?;
        fs::write(&receipt_path, render_json(&receipt)?).map_err(|err| {
            HostError::new(
                "io",
                format!("failed to write {}: {err}", receipt_path.display()),
            )
        })?;
        let policy_path = safe_join(dir, "ink_policy.v1.json")?;
        fs::write(&policy_path, render_json(&policy)?).map_err(|err| {
            HostError::new(
                "io",
                format!("failed to write {}: {err}", policy_path.display()),
            )
        })?;
        let plugin_manifest_path = safe_join(dir, "ink_plugin_manifest.v1.json")?;
        fs::write(
            &plugin_manifest_path,
            render_json(&normalized.plugin_manifest)?,
        )
        .map_err(|err| {
            HostError::new(
                "io",
                format!("failed to write {}: {err}", plugin_manifest_path.display()),
            )
        })?;
    }
    let verification = verify_document(&receipt)?;
    Ok(GateResult {
        receipt,
        manifest,
        policy,
        plugin_manifest: normalized.plugin_manifest,
        verification,
        artifacts_written: written_paths,
    })
}

pub fn demo(out_dir: Option<&Path>) -> Result<GateResult> {
    gate_request(
        GateRequest {
            adapter: AdapterName::DeterministicDemo,
            receipt_id: None,
            action_id: None,
            receipt_profile: Some(DEFAULT_PROFILE.to_string()),
            policy: None,
            requires_human_review: false,
            controls: vec![ControlObservationDocument {
                control_type: ControlTypeDocument::HumanReview,
                action_hash: DigestReference::sha256_hex(b"action:demo"),
                status: ControlStatusDocument::Approved,
                actor_hash: DigestReference::sha256_hex(b"actor:demo-reviewer"),
                observed_at: TimestampDocument::now()?,
                evidence_hash: None,
            }],
            issuer_organization_id: Some(DEFAULT_ORG.to_string()),
            input: json!({}),
        },
        out_dir,
    )
}

pub fn doctor() -> DoctorReport {
    DoctorReport {
        status: "ready".to_string(),
        version: VERSION.to_string(),
        built_in_adapters: vec![
            "deterministic_demo".to_string(),
            "replay_fixture".to_string(),
            "openrouter_reference".to_string(),
        ],
        plugin_runtime: "builtin_reference_now;wasi_component_v1_deferred".to_string(),
        py_bridge: "pyo3_optional".to_string(),
        signer: DEFAULT_KEY_ID.to_string(),
    }
}

pub fn demo_json(out_dir: Option<&Path>) -> Result<String> {
    render_json(&demo(out_dir)?)
}

pub fn gate_json(request_json: &str, out_dir: Option<&Path>) -> Result<String> {
    let request: GateRequest = parse_json(request_json)?;
    render_json(&gate_request(request, out_dir)?)
}

pub fn verify_json(receipt_json: &str) -> Result<String> {
    let receipt: ReceiptDocument = parse_json(receipt_json)?;
    render_json(&verify_document(&receipt)?)
}

pub fn compare_json(left_receipt_json: &str, right_receipt_json: &str) -> Result<String> {
    let left: ReceiptDocument = parse_json(left_receipt_json)?;
    let right: ReceiptDocument = parse_json(right_receipt_json)?;
    render_json(&compare_documents(&left, &right)?)
}

pub fn doctor_json() -> Result<String> {
    render_json(&doctor())
}

pub fn verify_input_json(input: &str) -> Result<String> {
    let receipt: ReceiptDocument = parse_path_or_json(input)?;
    render_json(&verify_document(&receipt)?)
}

pub fn compare_input_json(left: &str, right: &str) -> Result<String> {
    let left_receipt: ReceiptDocument = parse_path_or_json(left)?;
    let right_receipt: ReceiptDocument = parse_path_or_json(right)?;
    render_json(&compare_documents(&left_receipt, &right_receipt)?)
}

pub fn gate_input_json(input: &str, out_dir: Option<&Path>) -> Result<String> {
    let request: GateRequest = parse_path_or_json(input)?;
    render_json(&gate_request(request, out_dir)?)
}

pub fn load_receipt(input: &str) -> Result<ReceiptDocument> {
    parse_path_or_json(input)
}

#[cfg(test)]
mod tests {
    use std::vec::Vec;

    use super::*;
    use inkreceipts_core::limits::MAX_RULES;

    fn sample_openrouter_input() -> OpenrouterReferenceInput {
        OpenrouterReferenceInput {
            model_slug: "openrouter/qwen-3".to_string(),
            provider_model_id: "qwen-3".to_string(),
            request: json!({
                "messages":[{"role":"user","content":"hello"}],
                "temperature":0.0
            }),
            response: json!({
                "choices":[{"message":{"content":"hi"}}],
                "usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}
            }),
            output_text: None,
            structured_output: None,
            provider_metadata: None,
            provider_pinned: true,
            fallbacks_allowed: false,
        }
    }

    fn zero_digest_reference() -> DigestReference {
        DigestReference {
            algorithm: "sha-256".to_string(),
            digest: "0000000000000000000000000000000000000000000000000000000000000000".to_string(),
        }
    }

    #[test]
    fn safe_join_rejects_escape() {
        let root = tempfile_root();
        assert!(safe_join(&root, "../escape.txt").is_err());
    }

    #[test]
    fn demo_gate_and_verify_roundtrip() {
        let temp = tempfile_root();
        let result = demo(Some(&temp)).expect("demo result");
        assert_eq!(result.receipt.kind, RECEIPT_KIND);
        assert_eq!(result.verification.status, DecisionDocument::Pass);

        let receipt_path = temp.join("ink_receipt.v2.json");
        let report = verify_input_json(receipt_path.to_str().expect("utf-8 path"))
            .expect("verify from path");
        assert!(report.contains("\"signature_valid\": true"));
    }

    #[test]
    fn openrouter_reference_normalizes_and_compares() {
        let base_request = GateRequest {
            adapter: AdapterName::OpenrouterReference,
            receipt_id: None,
            action_id: Some("action_same".to_string()),
            receipt_profile: Some(DEFAULT_PROFILE.to_string()),
            policy: None,
            requires_human_review: false,
            controls: vec![],
            issuer_organization_id: Some(DEFAULT_ORG.to_string()),
            input: json!({
                "model_slug": "openrouter/qwen-3",
                "provider_model_id": "qwen-3",
                "request": {"messages":[{"role":"user","content":"hello"}],"temperature":0.0},
                "response": {"choices":[{"message":{"content":"hi"}}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}},
                "provider_pinned": true,
                "fallbacks_allowed": false
            }),
        };
        let left = gate_request(
            GateRequest {
                receipt_id: Some("ir_left".to_string()),
                ..base_request.clone()
            },
            None,
        )
        .expect("left gate");
        let right = gate_request(
            GateRequest {
                receipt_id: Some("ir_right".to_string()),
                ..base_request
            },
            None,
        )
        .expect("right gate");
        let comparison = compare_documents(&left.receipt, &right.receipt).expect("compare");
        assert!(comparison.comparable);
        assert!(comparison.same_action);
    }

    #[test]
    fn verify_document_surfaces_core_timestamp_validation() {
        let mut result = demo(None).expect("demo result");
        result.receipt.issued_at.nanos = 1_000_000_000;

        let err = verify_document(&result.receipt).expect_err("invalid timestamp must fail");
        assert_eq!(err.kind, "clock");
        assert!(err.message.contains("timestamp nanoseconds"));
    }

    #[test]
    fn gate_request_surfaces_core_rule_limit_validation() {
        let mut rules = Vec::with_capacity(MAX_RULES + 1);
        for index in 0..=MAX_RULES {
            rules.push(PolicyRuleDocument {
                id: format!("rule-{index}"),
                priority: index as u16,
                effect: DecisionDocument::Warn,
                reason_code: "RULE_BOUND".to_string(),
                condition: ConditionSpec::Always,
            });
        }
        let request = GateRequest {
            adapter: AdapterName::DeterministicDemo,
            receipt_id: Some("ir_overflow".to_string()),
            action_id: Some("action_overflow".to_string()),
            receipt_profile: Some(DEFAULT_PROFILE.to_string()),
            policy: Some(PolicyDocument {
                kind: POLICY_KIND.to_string(),
                schema: POLICY_SCHEMA.to_string(),
                schema_version: "1.0.0".to_string(),
                id: "too-many-rules".to_string(),
                version: DEFAULT_POLICY_VERSION.to_string(),
                default_decision: DecisionDocument::Warn,
                rules,
            }),
            requires_human_review: false,
            controls: vec![],
            issuer_organization_id: Some(DEFAULT_ORG.to_string()),
            input: json!({}),
        };

        let err = gate_request(request, None).expect_err("policy should exceed core rule limits");
        assert_eq!(err.kind, "policy");
        assert!(err.message.contains("maximum rule count"));
    }

    #[test]
    fn manifest_validation_surfaces_core_artifact_checks() {
        let mut result = demo(None).expect("demo result");
        result.manifest.artifacts[0].media_type = "application json".to_string();
        result.manifest.manifest_hash = digest_reference_json(&manifest_hash_input(
            &result.manifest.action_id,
            &result.manifest.artifacts,
        ))
        .expect("manifest hash");

        let err = validate_manifest_document(&result.manifest)
            .expect_err("invalid media type must fail manifest validation");
        assert_eq!(err.kind, "manifest");
        assert!(err.message.contains("media type"));
    }

    #[test]
    fn deterministic_demo_bundle_rejects_profile_drift() {
        let mut bundle =
            deterministic_demo_bundle(DeterministicDemoInput::default()).expect("demo bundle");
        bundle.model.plugin.plugin_id_hint = "builtin.other".to_string();

        let err = validate_normalized_bundle(AdapterName::DeterministicDemo, &bundle)
            .expect_err("profile drift must fail");
        assert_eq!(err.kind, "model");
        assert!(err.message.contains("plugin_id_hint") || err.message.contains("built-in"));
    }

    #[test]
    fn openrouter_reference_bundle_rejects_profile_drift() {
        let mut bundle =
            openrouter_reference_bundle(sample_openrouter_input()).expect("openrouter bundle");
        bundle.runtime.provider_routing.data_collection_policy =
            DataCollectionPolicyDocument::Unknown;
        bundle.model.runtime = bundle.runtime.clone();

        let err = validate_normalized_bundle(AdapterName::OpenrouterReference, &bundle)
            .expect_err("profile drift must fail");
        assert_eq!(err.kind, "model");
        assert!(err.message.contains("openrouter_reference"));
    }

    #[test]
    fn replay_fixture_accepts_generic_valid_combo_and_rejects_invalid_identity() {
        let source =
            openrouter_reference_bundle(sample_openrouter_input()).expect("openrouter bundle");
        let mut replay_model = source.model.clone();
        replay_model.runtime.runtime_kind = RuntimeKindDocument::ReplayOnly;
        replay_model.runtime.execution_topology = ExecutionTopologyDocument::ReplayFile;
        replay_model.runtime.replay_strength = ReplayStrengthDocument::DeclaredOnly;
        replay_model.runtime.determinism = DeterminismClaimDocument::Unknown;
        replay_model.runtime.isolation = IsolationClaimDocument::Unknown;

        let valid_bundle = replay_fixture_bundle(ReplayFixtureInput {
            model: replay_model.clone(),
            artifacts: vec![],
        })
        .expect("replay bundle");
        validate_normalized_bundle(AdapterName::ReplayFixture, &valid_bundle)
            .expect("generic replay bundle should be valid");

        replay_model.identity.identity_evidence = IdentityEvidenceDocument::Declared;
        let invalid_bundle = replay_fixture_bundle(ReplayFixtureInput {
            model: replay_model,
            artifacts: vec![],
        })
        .expect("invalid replay bundle");
        let err = validate_normalized_bundle(AdapterName::ReplayFixture, &invalid_bundle)
            .expect_err("invalid replay identity must fail");
        assert_eq!(err.kind, "model");
    }

    #[test]
    fn manifest_validation_rejects_zero_artifact_digest_and_hash_mismatch() {
        let mut result = demo(None).expect("demo result");
        result.manifest.artifacts[0].content_hash = zero_digest_reference();
        result.manifest.manifest_hash = digest_reference_json(&manifest_hash_input(
            &result.manifest.action_id,
            &result.manifest.artifacts,
        ))
        .expect("manifest hash");

        let err = validate_manifest_document(&result.manifest)
            .expect_err("zero artifact digest must fail");
        assert_eq!(err.kind, "manifest");
        assert!(err.message.contains("content_hash"));

        let mut result = demo(None).expect("demo result");
        result.manifest.manifest_hash = DigestReference::sha256_hex(b"wrong-manifest");
        let err = validate_manifest_document(&result.manifest)
            .expect_err("manifest hash mismatch must fail");
        assert_eq!(err.kind, "manifest");
        assert!(err.message.contains("canonical action/artifact binding"));
    }

    fn tempfile_root() -> PathBuf {
        let mut path = std::env::temp_dir();
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("clock")
            .as_nanos();
        path.push(format!("inkreceipts-host-test-{nonce}"));
        fs::create_dir_all(&path).expect("create tempdir");
        path
    }
}
