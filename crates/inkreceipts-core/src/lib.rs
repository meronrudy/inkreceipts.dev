#![no_std]
#![forbid(unsafe_code)]

#[cfg(test)]
extern crate std;

pub mod compare;
pub mod controls;
pub mod digest;
pub mod domain;
pub mod error;
pub mod limits;
pub mod manifest;
pub mod model_waist;
pub mod policy;
pub mod receipt;
pub mod signing;
pub mod types;
pub mod verify;

#[cfg(test)]
mod tests {
    use std::vec::Vec;

    use ed25519_dalek::{Signer, SigningKey};

    use crate::compare::{compare_receipts, ComparisonOut, VerifiedReceiptSummary};
    use crate::controls::{ControlObservation, ControlSet, ControlStatus, ControlType};
    use crate::domain::DomainTag;
    use crate::limits::{MAX_CONDITIONS, MAX_REASONS, MAX_REASON_CODE_LEN, MAX_RULES};
    use crate::manifest::{ArtifactRef, ArtifactType, ManifestBinding, MediaType};
    use crate::policy::{
        evaluate_policy, CompiledPolicy, CompiledRule, ConditionNode, ConditionOp, ConditionValue,
        EvaluationOut, PolicyInput, ReasonWriter, RuleEffect,
    };
    use crate::receipt::{
        build_receipt_payload, IssuerClaim, PolicyBinding, ReasonList, ReceiptInput,
        ReceiptPayload, ReceiptSchemaVersion,
    };
    use crate::signing::{model_waist_hash, opaque_manifest_digest, receipt_signing_digest};
    use crate::types::{
        BoundedBytes, Decision, Ed25519PublicKey, Ed25519Signature, Sha256Digest, TimestampUtc,
    };
    use crate::verify::{verify_receipt, TrustedIssuer, VerificationOut};
    use crate::{
        digest::hash_bytes,
        model_waist::{
            DataCollectionPolicy, DeterminismClaim, ExecutionTopology, FinishReason,
            IdentityEvidence, MaintainerClass, ModelClass, ModelIdentityClaim,
            ModelInvocationClaim, ModelObservationClaim, ModelWaist, NormalizationClaim,
            PluginApiVersion, PluginClaim, PluginTrustLevel, ProviderRoutingClaim, ReplayStrength,
            RequestedOutput, RuntimeClaim, RuntimeKind, TokenUsage,
        },
    };

    fn bounded<const N: usize>(value: &'static str) -> BoundedBytes<'static, N> {
        BoundedBytes::new(value.as_bytes()).expect("bounded bytes")
    }

    fn digest(byte: u8) -> Sha256Digest {
        Sha256Digest([byte; 32])
    }

    fn zero_digest() -> Sha256Digest {
        Sha256Digest::ZERO
    }

    fn sample_runtime() -> RuntimeClaim {
        RuntimeClaim {
            runtime_kind: RuntimeKind::HostedModelApi,
            execution_topology: ExecutionTopology::RemoteProvider,
            replay_strength: ReplayStrength::RequestResponseBound,
            determinism: DeterminismClaim::BestEffort,
            isolation: crate::model_waist::IsolationClaim::Shared,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: false,
                provider_pinned: true,
                data_collection_policy: DataCollectionPolicy::DeclaredDeny,
            },
        }
    }

    fn sample_model() -> ModelWaist<'static> {
        ModelWaist {
            identity: ModelIdentityClaim {
                model_class: ModelClass::HostedApi,
                model_ref_hash: digest(1),
                model_slug: bounded("gpt-claim-router"),
                identity_evidence: IdentityEvidence::ProviderDeclared {
                    provider_model_id_hash: digest(2),
                },
            },
            invocation: ModelInvocationClaim {
                action_hash: digest(3),
                messages_hash: digest(4),
                system_prompt_hash: Some(digest(5)),
                tool_spec_hash: None,
                response_schema_hash: Some(digest(6)),
                parameters_hash: digest(7),
                requested_output: RequestedOutput::JsonSchema {
                    schema_hash: digest(6),
                },
            },
            observation: ModelObservationClaim {
                output_text_hash: Some(digest(9)),
                structured_output_hash: Some(digest(10)),
                provider_metadata_hash: Some(digest(11)),
                finish_reason: FinishReason::Stop,
                usage: TokenUsage {
                    input_tokens: Some(128),
                    output_tokens: Some(64),
                    total_tokens: Some(192),
                },
            },
            runtime: sample_runtime(),
            plugin: PluginClaim {
                plugin_id_hash: digest(12),
                plugin_version_hash: digest(13),
                plugin_api_version: PluginApiVersion::V1,
                maintainer_class: MaintainerClass::FirstPartyReference,
                trust_level: PluginTrustLevel::FirstPartyReference,
                normalization: NormalizationClaim {
                    input_normalized: true,
                    output_normalized: true,
                    raw_request_preserved: true,
                    raw_response_preserved: true,
                    secrets_redacted: true,
                },
                plugin_manifest_hash: digest(14),
                plugin_id_hint: bounded("first-party.reference"),
            },
        }
    }

    fn sample_payload<'a>(
        reasons: &'a [BoundedBytes<'a, MAX_REASON_CODE_LEN>],
    ) -> ReceiptPayload<'a> {
        build_receipt_payload(ReceiptInput {
            payload: ReceiptPayload {
                schema_version: ReceiptSchemaVersion::V1,
                receipt_id: bounded("ir_100"),
                receipt_profile: bounded("ai-risk-receipt-v1"),
                action_id: bounded("action-42"),
                issued_at: TimestampUtc::new(1_720_000_000, 42).expect("timestamp"),
                issuer: IssuerClaim {
                    issuer_key_id: bounded("ink:key:test"),
                    issuer_org_id: Some(bounded("example-org")),
                },
                manifest_hash: digest(15),
                policy: PolicyBinding {
                    policy_id: bounded("regulated-ai-routing"),
                    policy_version: bounded("1.0.0"),
                    policy_hash: digest(16),
                },
                runtime: sample_runtime(),
                model: sample_model(),
                decision: Decision::Pass,
                reasons: ReasonList::new(reasons).expect("reason list"),
                evidence_summary_hash: digest(17),
                controls_summary_hash: digest(18),
            },
        })
        .expect("receipt payload")
    }

    fn sample_policy<'a>(
        rules: &'a [CompiledRule<'a>],
        conditions: &'a [ConditionNode],
    ) -> CompiledPolicy<'a> {
        CompiledPolicy::new(
            bounded("demo-policy"),
            bounded("1"),
            digest(31),
            rules,
            conditions,
            Decision::Warn,
        )
        .expect("compiled policy")
    }

    #[test]
    fn bounded_bytes_reject_non_ascii_and_overflow() {
        assert!(BoundedBytes::<4>::new(b"hello").is_err());
        assert!(BoundedBytes::<4>::new(b"\n").is_err());
        assert!(BoundedBytes::<4>::new(b"ok").is_ok());
    }

    #[test]
    fn timestamp_rejects_invalid_nanoseconds() {
        assert!(TimestampUtc::new(1, 1_000_000_000).is_err());
        assert!(TimestampUtc::new(1, 999_999_999).is_ok());
    }

    #[test]
    fn core_rejects_zero_commitment_digests() {
        let mut model = sample_model();
        model.identity.model_ref_hash = zero_digest();
        assert!(model.validate().is_err());

        let mut model = sample_model();
        model.invocation.parameters_hash = zero_digest();
        assert!(model.validate().is_err());

        let mut model = sample_model();
        model.observation.output_text_hash = Some(zero_digest());
        assert!(model.validate().is_err());

        let mut model = sample_model();
        model.plugin.plugin_manifest_hash = zero_digest();
        assert!(model.validate().is_err());

        let reasons = [bounded("POLICY_OK")];
        let mut payload = sample_payload(&reasons);
        payload.policy.policy_hash = zero_digest();
        assert!(payload.validate().is_err());

        let mut payload = sample_payload(&reasons);
        payload.manifest_hash = zero_digest();
        assert!(payload.validate().is_err());

        let artifact_with_zero_path = ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            zero_digest(),
            10,
            digest(70),
            None,
            bounded("artifacts/manifest.json"),
        );
        assert!(artifact_with_zero_path.is_err());

        let valid_artifact = ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            digest(71),
            10,
            digest(72),
            None,
            bounded("artifacts/manifest.json"),
        )
        .expect("artifact");
        assert!(
            ManifestBinding::new(bounded("action-42"), zero_digest(), &[valid_artifact]).is_err()
        );

        assert!(VerifiedReceiptSummary::new(
            b"action-42",
            zero_digest(),
            digest(73),
            digest(74),
            Decision::Pass,
        )
        .is_err());
    }

    #[test]
    fn model_identity_matrix_rejects_invalid_evidence_classes() {
        let mut hosted = sample_model();
        hosted.identity.identity_evidence = IdentityEvidence::Declared;
        assert!(hosted.validate().is_err());

        let mut replay = sample_model();
        replay.identity.model_class = ModelClass::Replay;
        replay.identity.identity_evidence = IdentityEvidence::ProviderDeclared {
            provider_model_id_hash: digest(75),
        };
        assert!(replay.validate().is_err());

        let mut demo = sample_model();
        demo.identity.model_class = ModelClass::DeterministicDemo;
        demo.identity.identity_evidence = IdentityEvidence::ContainerHashed {
            image_hash: digest(76),
        };
        assert!(demo.validate().is_err());

        let mut open_weight = sample_model();
        open_weight.identity.model_class = ModelClass::OpenWeight;
        open_weight.identity.identity_evidence = IdentityEvidence::Declared;
        assert!(open_weight.validate().is_err());
    }

    #[test]
    fn runtime_matrix_rejects_invalid_topology_and_replay_claims() {
        let invalid_demo = RuntimeClaim {
            runtime_kind: RuntimeKind::DeterministicDemo,
            execution_topology: ExecutionTopology::LocalProcess,
            replay_strength: ReplayStrength::FullyReplayable,
            determinism: DeterminismClaim::DeterministicReplay,
            isolation: crate::model_waist::IsolationClaim::DedicatedProcess,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: false,
                provider_pinned: true,
                data_collection_policy: DataCollectionPolicy::DeclaredDeny,
            },
        };
        assert!(invalid_demo.validate().is_err());

        let invalid_hosted = RuntimeClaim {
            runtime_kind: RuntimeKind::HostedModelApi,
            execution_topology: ExecutionTopology::RemoteProvider,
            replay_strength: ReplayStrength::FullyReplayable,
            determinism: DeterminismClaim::BestEffort,
            isolation: crate::model_waist::IsolationClaim::Shared,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: false,
                provider_pinned: true,
                data_collection_policy: DataCollectionPolicy::DeclaredDeny,
            },
        };
        assert!(invalid_hosted.validate().is_err());

        let invalid_local = RuntimeClaim {
            runtime_kind: RuntimeKind::LocalOpenWeightModel,
            execution_topology: ExecutionTopology::RemoteProvider,
            replay_strength: ReplayStrength::InputWeightsConfigBound,
            determinism: DeterminismClaim::BestEffort,
            isolation: crate::model_waist::IsolationClaim::DedicatedProcess,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: false,
                provider_pinned: true,
                data_collection_policy: DataCollectionPolicy::DeclaredDeny,
            },
        };
        assert!(invalid_local.validate().is_err());

        let invalid_replay = RuntimeClaim {
            runtime_kind: RuntimeKind::ReplayOnly,
            execution_topology: ExecutionTopology::ReplayFile,
            replay_strength: ReplayStrength::NotReplayable,
            determinism: DeterminismClaim::Unknown,
            isolation: crate::model_waist::IsolationClaim::Unknown,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: false,
                provider_pinned: false,
                data_collection_policy: DataCollectionPolicy::Unknown,
            },
        };
        assert!(invalid_replay.validate().is_err());
    }

    #[test]
    fn observation_and_plugin_semantics_reject_invalid_states() {
        let observation = ModelObservationClaim {
            output_text_hash: None,
            structured_output_hash: None,
            provider_metadata_hash: None,
            finish_reason: FinishReason::Unknown,
            usage: TokenUsage {
                input_tokens: Some(4),
                output_tokens: Some(5),
                total_tokens: Some(8),
            },
        };
        assert!(observation.validate().is_err());

        let observation = ModelObservationClaim {
            output_text_hash: Some(digest(80)),
            structured_output_hash: None,
            provider_metadata_hash: None,
            finish_reason: FinishReason::Stop,
            usage: TokenUsage {
                input_tokens: Some(4),
                output_tokens: Some(5),
                total_tokens: Some(8),
            },
        };
        assert!(observation.validate().is_err());

        let plugin = PluginClaim {
            plugin_id_hash: digest(81),
            plugin_version_hash: digest(82),
            plugin_api_version: PluginApiVersion::V1,
            maintainer_class: MaintainerClass::UserLocal,
            trust_level: PluginTrustLevel::ThirdPartyTrusted,
            normalization: NormalizationClaim {
                input_normalized: true,
                output_normalized: true,
                raw_request_preserved: true,
                raw_response_preserved: true,
                secrets_redacted: true,
            },
            plugin_manifest_hash: digest(83),
            plugin_id_hint: bounded("user.local"),
        };
        assert!(plugin.validate().is_err());

        let plugin = PluginClaim {
            plugin_id_hash: digest(84),
            plugin_version_hash: digest(85),
            plugin_api_version: PluginApiVersion::V1,
            maintainer_class: MaintainerClass::ThirdParty,
            trust_level: PluginTrustLevel::FirstPartyReference,
            normalization: NormalizationClaim {
                input_normalized: true,
                output_normalized: true,
                raw_request_preserved: true,
                raw_response_preserved: true,
                secrets_redacted: true,
            },
            plugin_manifest_hash: digest(86),
            plugin_id_hint: bounded("third.party"),
        };
        assert!(plugin.validate().is_err());
    }

    #[test]
    fn policy_evaluation_uses_bounded_conditions() {
        let conditions = [
            ConditionNode {
                op: ConditionOp::RuntimeKindEquals,
                left: None,
                right: None,
                value: ConditionValue::RuntimeKind(RuntimeKind::HostedModelApi),
            },
            ConditionNode {
                op: ConditionOp::ProviderFallbacksAllowed,
                left: None,
                right: None,
                value: ConditionValue::Bool(false),
            },
            ConditionNode {
                op: ConditionOp::And,
                left: Some(0),
                right: Some(1),
                value: ConditionValue::None,
            },
        ];
        let rules = [CompiledRule {
            rule_id_hash: digest(30),
            priority: 0,
            root: 2,
            effect: RuleEffect::Pass,
            reason_code: bounded("RUNTIME_BOUND"),
        }];
        let policy = sample_policy(&rules, &conditions);
        let controls = ControlSet { observations: &[] };
        let input = PolicyInput {
            runtime: &sample_runtime(),
            model: &sample_model(),
            controls: &controls,
            requires_human_review: false,
        };
        let mut reason_slots = [&b""[..]; 4];
        let mut out = EvaluationOut {
            decision: Decision::Warn,
            reasons: ReasonWriter::new(&mut reason_slots),
        };
        evaluate_policy(input, policy, &mut out).expect("policy evaluation");
        assert_eq!(out.decision, Decision::Pass.combine(Decision::Warn));
        assert_eq!(out.reasons.len(), 1);
        assert_eq!(out.reasons.as_slice()[0], b"RUNTIME_BOUND");
    }

    #[test]
    fn policy_rejects_invalid_graph_shapes_and_rule_limits() {
        let invalid_graph = [ConditionNode {
            op: ConditionOp::And,
            left: Some(0),
            right: Some(0),
            value: ConditionValue::None,
        }];
        let rules = [CompiledRule {
            rule_id_hash: digest(32),
            priority: 0,
            root: 0,
            effect: RuleEffect::Fail,
            reason_code: bounded("BROKEN_GRAPH"),
        }];
        assert!(CompiledPolicy::new(
            bounded("broken"),
            bounded("1"),
            digest(33),
            &rules,
            &invalid_graph,
            Decision::Warn,
        )
        .is_err());

        let mut too_many_rules = Vec::with_capacity(MAX_RULES + 1);
        let conditions = [ConditionNode {
            op: ConditionOp::Always,
            left: None,
            right: None,
            value: ConditionValue::None,
        }];
        for index in 0..=MAX_RULES {
            too_many_rules.push(CompiledRule {
                rule_id_hash: digest(index as u8),
                priority: index as u16,
                root: 0,
                effect: RuleEffect::Warn,
                reason_code: bounded("RULE_BOUND"),
            });
        }
        assert!(CompiledPolicy::new(
            bounded("too-many-rules"),
            bounded("1"),
            digest(34),
            too_many_rules.as_slice(),
            &conditions,
            Decision::Warn,
        )
        .is_err());

        let mut too_many_conditions = Vec::with_capacity(MAX_CONDITIONS + 1);
        for _ in 0..=MAX_CONDITIONS {
            too_many_conditions.push(ConditionNode {
                op: ConditionOp::Always,
                left: None,
                right: None,
                value: ConditionValue::None,
            });
        }
        let rules = [CompiledRule {
            rule_id_hash: digest(35),
            priority: 0,
            root: 0,
            effect: RuleEffect::Warn,
            reason_code: bounded("COND_BOUND"),
        }];
        assert!(CompiledPolicy::new(
            bounded("too-many-conditions"),
            bounded("1"),
            digest(36),
            &rules,
            too_many_conditions.as_slice(),
            Decision::Warn,
        )
        .is_err());
    }

    #[test]
    fn receipt_signature_verification_roundtrip() {
        let reasons = [bounded("POLICY_OK")];
        let payload = sample_payload(&reasons);
        let digest = receipt_signing_digest(&payload).expect("receipt digest");
        let signing_key = SigningKey::from_bytes(&[7u8; 32]);
        let signature = signing_key.sign(digest.as_bytes());
        let verifying_key = signing_key.verifying_key();
        let mut reason_slots = [&b""[..]; 4];
        let mut out = VerificationOut {
            decision: Decision::Fail,
            reasons: ReasonWriter::new(&mut reason_slots),
            signature_valid: false,
            issuer_trusted: false,
        };
        verify_receipt(
            &payload,
            Ed25519Signature(signature.to_bytes()),
            TrustedIssuer::new(
                bounded("ink:key:test"),
                Ed25519PublicKey(verifying_key.to_bytes()),
            )
            .expect("issuer"),
            &mut out,
        )
        .expect("receipt verify");
        assert!(out.signature_valid);
        assert!(out.issuer_trusted);
        assert_eq!(out.decision, Decision::Pass);
        assert_eq!(out.reasons.len(), 1);
        assert_eq!(out.reasons.as_slice()[0], b"POLICY_OK");
    }

    #[test]
    fn receipt_signing_digest_changes_with_trust_critical_fields_and_domains() {
        let reasons = [bounded("POLICY_OK")];
        let payload = sample_payload(&reasons);
        let left = receipt_signing_digest(&payload).expect("left digest");
        let mut changed_payload = payload;
        changed_payload.decision = Decision::Fail;
        let right = receipt_signing_digest(&changed_payload).expect("right digest");
        assert_ne!(left, right);

        let model_digest = model_waist_hash(&payload.model).expect("model digest");
        let same_bytes_other_domain = hash_bytes(DomainTag::ModelWaistV1, b"same-evidence");
        let opaque = opaque_manifest_digest(b"same-evidence");
        assert_ne!(same_bytes_other_domain, opaque);
        assert_ne!(model_digest, left);
    }

    #[test]
    fn verify_rejects_wrong_issuer_and_small_reason_buffer() {
        let reasons = [bounded("POLICY_OK"), bounded("SECOND_REASON")];
        let payload = sample_payload(&reasons);
        let signing_key = SigningKey::from_bytes(&[7u8; 32]);
        let digest = receipt_signing_digest(&payload).expect("receipt digest");
        let signature = signing_key.sign(digest.as_bytes());
        let verifying_key = signing_key.verifying_key();

        let mut wrong_issuer_slots = [&b""[..]; 4];
        let mut wrong_issuer_out = VerificationOut {
            decision: Decision::Fail,
            reasons: ReasonWriter::new(&mut wrong_issuer_slots),
            signature_valid: false,
            issuer_trusted: false,
        };
        assert!(verify_receipt(
            &payload,
            Ed25519Signature(signature.to_bytes()),
            TrustedIssuer::new(
                bounded("ink:key:other"),
                Ed25519PublicKey(verifying_key.to_bytes())
            )
            .expect("issuer"),
            &mut wrong_issuer_out,
        )
        .is_err());

        let mut one_slot = [&b""[..]; 1];
        let mut small_buffer_out = VerificationOut {
            decision: Decision::Fail,
            reasons: ReasonWriter::new(&mut one_slot),
            signature_valid: false,
            issuer_trusted: false,
        };
        assert!(verify_receipt(
            &payload,
            Ed25519Signature(signature.to_bytes()),
            TrustedIssuer::new(
                bounded("ink:key:test"),
                Ed25519PublicKey(verifying_key.to_bytes())
            )
            .expect("issuer"),
            &mut small_buffer_out,
        )
        .is_err());
    }

    #[test]
    fn control_presence_matches_only_positive_observations() {
        let observations = [ControlObservation {
            control_type: ControlType::HumanReview,
            action_hash: digest(40),
            status: ControlStatus::Approved,
            actor_hash: digest(41),
            observed_at: TimestampUtc::new(1, 0).expect("timestamp"),
            evidence_hash: None,
        }];
        let controls = ControlSet {
            observations: &observations,
        };
        controls.validate().expect("controls valid");
        assert!(controls.has_present(ControlType::HumanReview));
        assert!(!controls.has_present(ControlType::Approval));
    }

    #[test]
    fn manifest_validation_enforces_artifact_presence() {
        assert!(ManifestBinding::new(bounded("action-42"), digest(50), &[]).is_err());

        let artifacts = [ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            digest(51),
            10,
            digest(52),
            None,
            bounded("artifacts/manifest.json"),
        )
        .expect("artifact")];
        let binding =
            ManifestBinding::new(bounded("action-42"), digest(53), &artifacts).expect("manifest");
        binding.validate().expect("manifest valid");

        assert!(MediaType::new(bounded("application json")).is_err());
    }

    #[test]
    fn receipt_and_comparison_reject_structural_mismatches() {
        let reasons = [bounded("POLICY_OK")];
        let mut payload = sample_payload(&reasons);
        payload.runtime.provider_routing.fallbacks_allowed = true;
        assert!(build_receipt_payload(ReceiptInput { payload }).is_err());

        let left = VerifiedReceiptSummary::new(
            b"action-42",
            digest(60),
            digest(61),
            digest(62),
            Decision::Pass,
        )
        .expect("left summary");
        let right = VerifiedReceiptSummary::new(
            b"action-42",
            digest(60),
            digest(61),
            digest(62),
            Decision::Pass,
        )
        .expect("right summary");
        let mut out = ComparisonOut::default();
        compare_receipts(left, right, &mut out).expect("compare");
        assert!(out.comparable);

        let invalid_summary = VerifiedReceiptSummary {
            action_id: b"",
            manifest_hash: digest(63),
            policy_hash: digest(64),
            model_ref_hash: digest(65),
            decision: Decision::Warn,
        };
        assert!(invalid_summary.validate().is_err());
    }

    #[test]
    fn reason_list_rejects_overflow() {
        let reason = bounded("OVERFLOW_REASON");
        let reasons = [reason; MAX_REASONS + 1];
        assert!(ReasonList::new(&reasons).is_err());
    }
}
