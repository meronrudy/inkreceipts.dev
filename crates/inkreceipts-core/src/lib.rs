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

    #[test]
    fn sha256_digest_is_zero_and_validate_non_zero() {
        let zero = Sha256Digest::ZERO;
        assert!(zero.is_zero());
        assert!(zero.validate_non_zero("test").is_err());

        let non_zero = Sha256Digest([1u8; 32]);
        assert!(!non_zero.is_zero());
        assert!(non_zero.validate_non_zero("test").is_ok());
    }

    #[test]
    fn decision_rank_and_combine() {
        assert_eq!(Decision::Pass.rank(), 0);
        assert_eq!(Decision::Warn.rank(), 1);
        assert_eq!(Decision::Fail.rank(), 2);

        assert_eq!(Decision::Pass.combine(Decision::Fail), Decision::Fail);
        assert_eq!(Decision::Fail.combine(Decision::Pass), Decision::Fail);
        assert_eq!(Decision::Pass.combine(Decision::Warn), Decision::Warn);
        assert_eq!(Decision::Warn.combine(Decision::Pass), Decision::Warn);
        assert_eq!(Decision::Warn.combine(Decision::Warn), Decision::Warn);
        assert_eq!(Decision::Pass.combine(Decision::Pass), Decision::Pass);
    }

    #[test]
    fn bounded_bytes_edge_cases() {
        assert!(BoundedBytes::<4>::new(b"").is_err());
        assert!(BoundedBytes::<4>::new(b"\0").is_err());
        assert!(BoundedBytes::<4>::new(b"\t").is_err());
        assert!(BoundedBytes::<4>::new(b"\r").is_err());
        assert!(BoundedBytes::<4>::new(b" ").is_ok());
        assert!(BoundedBytes::<4>::new(b"~").is_ok());
        assert!(BoundedBytes::<4>::new(b"abcd").is_ok());
        assert!(BoundedBytes::<4>::new(b"abcde").is_err());
        assert!(BoundedBytes::<1>::new(b"a").is_ok());
        assert!(BoundedBytes::<1>::new(b"ab").is_err());
    }

    #[test]
    fn timestamp_utc_edge_cases() {
        assert!(TimestampUtc::new(-1, 0).is_ok());
        assert!(TimestampUtc::new(0, 0).is_ok());
        assert!(TimestampUtc::new(i64::MAX, 0).is_ok());
        assert!(TimestampUtc::new(i64::MIN, 0).is_ok());
        assert!(TimestampUtc::new(1, 999_999_999).is_ok());
        assert!(TimestampUtc::new(1, 1_000_000_000).is_err());
    }

    #[test]
    fn model_invocation_claim_requested_output_variants() {
        let base = ModelInvocationClaim {
            action_hash: digest(1),
            messages_hash: digest(2),
            system_prompt_hash: Some(digest(3)),
            tool_spec_hash: Some(digest(4)),
            response_schema_hash: Some(digest(5)),
            parameters_hash: digest(6),
            requested_output: RequestedOutput::Text,
        };
        assert!(base.validate().is_ok());

        let json_schema = ModelInvocationClaim {
            requested_output: RequestedOutput::JsonSchema { schema_hash: digest(7) },
            ..base
        };
        assert!(json_schema.validate().is_ok());

        let json_schema_bad = ModelInvocationClaim {
            requested_output: RequestedOutput::JsonSchema { schema_hash: zero_digest() },
            ..base
        };
        assert!(json_schema_bad.validate().is_err());

        let tool_calls = ModelInvocationClaim {
            requested_output: RequestedOutput::ToolCalls { tool_spec_hash: digest(8) },
            ..base
        };
        assert!(tool_calls.validate().is_ok());

        let tool_calls_bad = ModelInvocationClaim {
            requested_output: RequestedOutput::ToolCalls { tool_spec_hash: zero_digest() },
            ..base
        };
        assert!(tool_calls_bad.validate().is_err());

        let structured = ModelInvocationClaim {
            requested_output: RequestedOutput::Structured { schema_hash: digest(9) },
            ..base
        };
        assert!(structured.validate().is_ok());

        let structured_bad = ModelInvocationClaim {
            requested_output: RequestedOutput::Structured { schema_hash: zero_digest() },
            ..base
        };
        assert!(structured_bad.validate().is_err());
    }

    #[test]
    fn model_observation_claim_token_usage_invariants() {
        let valid = ModelObservationClaim {
            output_text_hash: Some(digest(1)),
            structured_output_hash: None,
            provider_metadata_hash: None,
            finish_reason: FinishReason::Stop,
            usage: TokenUsage {
                input_tokens: Some(10),
                output_tokens: Some(20),
                total_tokens: Some(30),
            },
        };
        assert!(valid.validate().is_ok());

        let mismatch = ModelObservationClaim {
            usage: TokenUsage {
                input_tokens: Some(10),
                output_tokens: Some(20),
                total_tokens: Some(25),
            },
            ..valid
        };
        assert!(mismatch.validate().is_err());

        let partial = ModelObservationClaim {
            usage: TokenUsage {
                input_tokens: Some(10),
                output_tokens: None,
                total_tokens: Some(10),
            },
            ..valid
        };
        assert!(partial.validate().is_ok());

        let all_none = ModelObservationClaim {
            usage: TokenUsage {
                input_tokens: None,
                output_tokens: None,
                total_tokens: None,
            },
            ..valid
        };
        assert!(all_none.validate().is_ok());
    }

    #[test]
    fn runtime_claim_all_matrix_combinations() {
        let valid_hosted = RuntimeClaim {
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
        };
        assert!(valid_hosted.validate().is_ok());

        let valid_local = RuntimeClaim {
            runtime_kind: RuntimeKind::LocalOpenWeightModel,
            execution_topology: ExecutionTopology::LocalProcess,
            replay_strength: ReplayStrength::InputWeightsConfigBound,
            determinism: DeterminismClaim::BestEffort,
            isolation: crate::model_waist::IsolationClaim::DedicatedProcess,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: true,
                provider_pinned: false,
                data_collection_policy: DataCollectionPolicy::Unknown,
            },
        };
        assert!(valid_local.validate().is_ok());

        let valid_demo = RuntimeClaim {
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
        assert!(valid_demo.validate().is_ok());

        let valid_replay = RuntimeClaim {
            runtime_kind: RuntimeKind::ReplayOnly,
            execution_topology: ExecutionTopology::ReplayFile,
            replay_strength: ReplayStrength::FullyReplayable,
            determinism: DeterminismClaim::DeterministicReplay,
            isolation: crate::model_waist::IsolationClaim::DedicatedProcess,
            provider_routing: ProviderRoutingClaim {
                fallbacks_allowed: false,
                provider_pinned: true,
                data_collection_policy: DataCollectionPolicy::DeclaredDeny,
            },
        };
        assert!(valid_replay.validate().is_ok());
    }

    #[test]
    fn plugin_claim_maintainer_trust_combinations() {
        let base = PluginClaim {
            plugin_id_hash: digest(1),
            plugin_version_hash: digest(2),
            plugin_api_version: PluginApiVersion::V1,
            normalization: NormalizationClaim {
                input_normalized: true,
                output_normalized: true,
                raw_request_preserved: true,
                raw_response_preserved: true,
                secrets_redacted: true,
            },
            plugin_manifest_hash: digest(3),
            plugin_id_hint: bounded("test.plugin"),
        };

        let valid_fp = PluginClaim {
            maintainer_class: MaintainerClass::FirstPartyReference,
            trust_level: PluginTrustLevel::FirstPartyReference,
            ..base
        };
        assert!(valid_fp.validate().is_ok());

        let valid_tp = PluginClaim {
            maintainer_class: MaintainerClass::ThirdParty,
            trust_level: PluginTrustLevel::ThirdPartyTrusted,
            ..base
        };
        assert!(valid_tp.validate().is_ok());

        let valid_user = PluginClaim {
            maintainer_class: MaintainerClass::UserLocal,
            trust_level: PluginTrustLevel::UserLocal,
            ..base
        };
        assert!(valid_user.validate().is_ok());

        let invalid_fp_tp = PluginClaim {
            maintainer_class: MaintainerClass::FirstPartyReference,
            trust_level: PluginTrustLevel::ThirdPartyTrusted,
            ..base
        };
        assert!(invalid_fp_tp.validate().is_err());

        let invalid_tp_fp = PluginClaim {
            maintainer_class: MaintainerClass::ThirdParty,
            trust_level: PluginTrustLevel::FirstPartyReference,
            ..base
        };
        assert!(invalid_tp_fp.validate().is_err());

        let invalid_user_tp = PluginClaim {
            maintainer_class: MaintainerClass::UserLocal,
            trust_level: PluginTrustLevel::ThirdPartyTrusted,
            ..base
        };
        assert!(invalid_user_tp.validate().is_err());
    }

    #[test]
    fn policy_condition_validation_edge_cases() {
        let conditions = [
            ConditionNode {
                op: ConditionOp::Always,
                left: None,
                right: None,
                value: ConditionValue::None,
            },
            ConditionNode {
                op: ConditionOp::Never,
                left: None,
                right: None,
                value: ConditionValue::None,
            },
        ];
        let rules = [CompiledRule {
            rule_id_hash: digest(1),
            priority: 0,
            root: 0,
            effect: RuleEffect::Pass,
            reason_code: bounded("ALWAYS"),
        }];
        let policy = CompiledPolicy::new(
            bounded("test"),
            bounded("1"),
            digest(2),
            &rules,
            &conditions,
            Decision::Warn,
        )
        .expect("policy");
        let input = PolicyInput {
            runtime: &sample_runtime(),
            model: &sample_model(),
            controls: &ControlSet { observations: &[] },
            requires_human_review: false,
        };
        let mut reason_slots = [&b""[..]; 4];
        let mut out = EvaluationOut {
            decision: Decision::Warn,
            reasons: ReasonWriter::new(&mut reason_slots),
        };
        evaluate_policy(input, policy, &mut out).expect("eval");
        assert_eq!(out.decision, Decision::Pass);

        let conditions_never = [
            ConditionNode {
                op: ConditionOp::Never,
                left: None,
                right: None,
                value: ConditionValue::None,
            },
        ];
        let rules_never = [CompiledRule {
            rule_id_hash: digest(3),
            priority: 0,
            root: 0,
            effect: RuleEffect::Fail,
            reason_code: bounded("NEVER"),
        }];
        let policy_never = CompiledPolicy::new(
            bounded("test"),
            bounded("1"),
            digest(4),
            &rules_never,
            &conditions_never,
            Decision::Warn,
        )
        .expect("policy");
        let mut out2 = EvaluationOut {
            decision: Decision::Warn,
            reasons: ReasonWriter::new(&mut reason_slots),
        };
        evaluate_policy(input, policy_never, &mut out2).expect("eval");
        assert_eq!(out2.decision, Decision::Warn);
    }

    #[test]
    fn policy_condition_child_index_ordering() {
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
                left: Some(1),
                right: Some(0),
                value: ConditionValue::None,
            },
        ];
        let rules = [CompiledRule {
            rule_id_hash: digest(1),
            priority: 0,
            root: 2,
            effect: RuleEffect::Pass,
            reason_code: bounded("ORDER"),
        }];
        assert!(CompiledPolicy::new(
            bounded("test"),
            bounded("1"),
            digest(2),
            &rules,
            &conditions,
            Decision::Warn,
        )
        .is_err());
    }

    #[test]
    fn policy_condition_all_ops() {
        let runtime = sample_runtime();
        let model = sample_model();
        let controls = ControlSet { observations: &[] };
        let input = PolicyInput {
            runtime: &runtime,
            model: &model,
            controls: &controls,
            requires_human_review: false,
        };

        let test_op = |op: ConditionOp, value: ConditionValue, expected: bool| {
            let conditions = [ConditionNode {
                op,
                left: None,
                right: None,
                value,
            }];
            let rules = [CompiledRule {
                rule_id_hash: digest(1),
                priority: 0,
                root: 0,
                effect: RuleEffect::Pass,
                reason_code: bounded("TEST"),
            }];
            let policy = CompiledPolicy::new(
                bounded("test"),
                bounded("1"),
                digest(2),
                &rules,
                &conditions,
                Decision::Warn,
            )
            .expect("policy");
            let mut reason_slots = [&b""[..]; 4];
            let mut out = EvaluationOut {
                decision: Decision::Warn,
                reasons: ReasonWriter::new(&mut reason_slots),
            };
            evaluate_policy(input, policy, &mut out).expect("eval");
            assert_eq!(out.decision == Decision::Pass, expected);
        };

        test_op(ConditionOp::Always, ConditionValue::None, true);
        test_op(ConditionOp::Never, ConditionValue::None, false);
        test_op(
            ConditionOp::RuntimeKindEquals,
            ConditionValue::RuntimeKind(RuntimeKind::HostedModelApi),
            true,
        );
        test_op(
            ConditionOp::RuntimeKindEquals,
            ConditionValue::RuntimeKind(RuntimeKind::LocalOpenWeightModel),
            false,
        );
        test_op(
            ConditionOp::ProviderFallbacksAllowed,
            ConditionValue::Bool(false),
            true,
        );
        test_op(
            ConditionOp::ProviderFallbacksAllowed,
            ConditionValue::Bool(true),
            false,
        );
        test_op(
            ConditionOp::ModelClassEquals,
            ConditionValue::ModelClass(ModelClass::HostedApi),
            true,
        );
        test_op(
            ConditionOp::ModelClassEquals,
            ConditionValue::ModelClass(ModelClass::OpenWeight),
            false,
        );
        test_op(
            ConditionOp::ReplayStrengthAtLeast,
            ConditionValue::ReplayStrength(ReplayStrength::RequestResponseBound),
            true,
        );
        test_op(
            ConditionOp::ReplayStrengthAtLeast,
            ConditionValue::ReplayStrength(ReplayStrength::FullyReplayable),
            false,
        );
        test_op(
            ConditionOp::DeterminismAtLeast,
            ConditionValue::DeterminismClaim(DeterminismClaim::BestEffort),
            true,
        );
        test_op(
            ConditionOp::DeterminismAtLeast,
            ConditionValue::DeterminismClaim(DeterminismClaim::DeterministicReplay),
            false,
        );
        test_op(
            ConditionOp::IsolationAtLeast,
            ConditionValue::IsolationClaim(crate::model_waist::IsolationClaim::Shared),
            true,
        );
        test_op(
            ConditionOp::IsolationAtLeast,
            ConditionValue::IsolationClaim(crate::model_waist::IsolationClaim::DedicatedProcess),
            false,
        );
        test_op(
            ConditionOp::DataCollectionPolicyEquals,
            ConditionValue::Digest(digest(1)),
            true,
        );
        test_op(
            ConditionOp::DataCollectionPolicyEquals,
            ConditionValue::Digest(digest(2)),
            false,
        );
        test_op(
            ConditionOp::ControlPresent,
            ConditionValue::ControlType(ControlType::HumanReview),
            false,
        );
        test_op(
            ConditionOp::RequiresHumanReview,
            ConditionValue::Bool(false),
            true,
        );
    }

    #[test]
    fn reason_writer_push_overflow() {
        let mut slots = [&b""[..]; 2];
        let mut writer = ReasonWriter::new(&mut slots);
        assert!(writer.push(bounded("REASON1")).is_ok());
        assert!(writer.push(bounded("REASON2")).is_ok());
        assert!(writer.push(bounded("REASON3")).is_err());
    }

    #[test]
    fn reason_code_length_validation() {
        let max_len = MAX_REASON_CODE_LEN;
        let ok = BoundedBytes::<{ max_len }>::new(&[b'A'; max_len]).expect("max len");
        let reason_list = ReasonList::new(&[ok]).expect("reason list");
        assert_eq!(reason_list.items.len(), 1);

        let too_long = BoundedBytes::<{ max_len }>::new(&[b'A'; max_len + 1]);
        assert!(too_long.is_err());
    }

    #[test]
    fn control_set_max_size() {
        let mut observations = Vec::new();
        for i in 0..crate::limits::MAX_CONTROLS {
            observations.push(ControlObservation {
                control_type: ControlType::HumanReview,
                action_hash: digest(i as u8),
                status: ControlStatus::Approved,
                actor_hash: digest((i + 100) as u8),
                observed_at: TimestampUtc::new(1, 0).expect("timestamp"),
                evidence_hash: None,
            });
        }
        let controls = ControlSet {
            observations: observations.as_slice(),
        };
        assert!(controls.validate().is_ok());

        observations.push(ControlObservation {
            control_type: ControlType::Approval,
            action_hash: digest(200),
            status: ControlStatus::Approved,
            actor_hash: digest(201),
            observed_at: TimestampUtc::new(1, 0).expect("timestamp"),
            evidence_hash: None,
        });
        let controls_overflow = ControlSet {
            observations: observations.as_slice(),
        };
        assert!(controls_overflow.validate().is_err());
    }

    #[test]
    fn digest_sink_functions() {
        use crate::digest::DigestSink;
        let mut sink = crate::digest::Sha256Sink::new(DomainTag::ModelWaistV1);
        crate::digest::write_field(&mut sink, 1, b"test");
        crate::digest::write_optional_field(&mut sink, 2, Some(b"optional"));
        crate::digest::write_optional_field(&mut sink, 3, None);
        let digest = sink.finalize();
        assert!(!digest.is_zero());

        let hash = crate::digest::hash_bytes(DomainTag::ReceiptCoreV1, b"data");
        assert!(!hash.is_zero());
    }

    #[test]
    fn domain_tag_as_bytes() {
        assert_eq!(DomainTag::ReceiptCoreV1.as_bytes(), b"ink.receipt.core.v1");
        assert_eq!(DomainTag::ModelWaistV1.as_bytes(), b"ink.model_waist.v1");
        assert_eq!(DomainTag::PolicyCoreV1.as_bytes(), b"ink.policy.core.v1");
    }

    #[test]
    fn limits_constants() {
        assert_eq!(crate::limits::MAX_REASONS, 32);
        assert_eq!(crate::limits::MAX_RULES, 32);
        assert_eq!(crate::limits::MAX_CONDITIONS, 128);
        assert_eq!(crate::limits::MAX_CONTROLS, 32);
        assert_eq!(crate::limits::MAX_REASON_CODE_LEN, 96);
        assert_eq!(crate::limits::MAX_ACTION_ID_LEN, 128);
        assert_eq!(crate::limits::MAX_ORG_ID_LEN, 128);
        assert_eq!(crate::limits::MAX_KEY_ID_LEN, 128);
        assert_eq!(crate::limits::MAX_MODEL_SLUG_LEN, 128);
        assert_eq!(crate::limits::MAX_PLUGIN_ID_HINT_LEN, 128);
        assert_eq!(crate::limits::MAX_ARTIFACT_PATH_LEN, 192);
    }

    #[test]
    fn manifest_binding_validation() {
        let artifacts = [ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            digest(1),
            10,
            digest(2),
            None,
            bounded("artifacts/manifest.json"),
        )
        .expect("artifact")];
        let binding = ManifestBinding::new(bounded("action-42"), digest(3), &artifacts).expect("manifest");
        assert!(binding.validate().is_ok());

        let empty_artifacts: &[ArtifactRef] = &[];
        assert!(ManifestBinding::new(bounded("action-42"), digest(4), empty_artifacts).is_err());
    }

    #[test]
    fn artifact_ref_validation() {
        let valid = ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            digest(1),
            10,
            digest(2),
            None,
            bounded("artifacts/manifest.json"),
        );
        assert!(valid.is_ok());

        let zero_content = ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            zero_digest(),
            10,
            digest(2),
            None,
            bounded("artifacts/manifest.json"),
        );
        assert!(zero_content.is_err());

        let zero_path = ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            digest(1),
            10,
            zero_digest(),
            None,
            bounded("artifacts/manifest.json"),
        );
        assert!(zero_path.is_err());

        let empty_path = ArtifactRef::new(
            ArtifactType::Manifest,
            MediaType::new(bounded("application/json")).expect("media type"),
            digest(1),
            10,
            digest(2),
            None,
            bounded(""),
        );
        assert!(empty_path.is_err());
    }

    #[test]
    fn media_type_validation() {
        assert!(MediaType::new(bounded("application/json")).is_ok());
        assert!(MediaType::new(bounded("text/plain")).is_ok());
        assert!(MediaType::new(bounded("application json")).is_err());
        assert!(MediaType::new(bounded("")).is_err());
    }

    #[test]
    fn verified_receipt_summary_validation() {
        let valid = crate::compare::VerifiedReceiptSummary::new(
            b"action-42",
            digest(1),
            digest(2),
            digest(3),
            Decision::Pass,
        );
        assert!(valid.is_ok());
        assert!(valid.expect("valid").validate().is_ok());

        let empty_action = crate::compare::VerifiedReceiptSummary::new(
            b"",
            digest(1),
            digest(2),
            digest(3),
            Decision::Pass,
        );
        assert!(empty_action.is_err());

        let zero_manifest = crate::compare::VerifiedReceiptSummary::new(
            b"action-42",
            zero_digest(),
            digest(2),
            digest(3),
            Decision::Pass,
        );
        assert!(zero_manifest.is_err());
    }

    #[test]
    fn compare_receipts_edge_cases() {
        let left = crate::compare::VerifiedReceiptSummary::new(
            b"action-42",
            digest(1),
            digest(2),
            digest(3),
            Decision::Pass,
        )
        .expect("left");
        let right = crate::compare::VerifiedReceiptSummary::new(
            b"action-42",
            digest(1),
            digest(2),
            digest(3),
            Decision::Pass,
        )
        .expect("right");
        let mut out = crate::compare::ComparisonOut::default();
        crate::compare::compare_receipts(left, right, &mut out).expect("compare");
        assert!(out.comparable);
        assert!(out.same_manifest);
        assert!(out.same_policy);
        assert!(out.same_model);
        assert_eq!(out.same_decision, Decision::Pass);

        let diff_manifest = crate::compare::VerifiedReceiptSummary::new(
            b"action-42",
            digest(4),
            digest(2),
            digest(3),
            Decision::Pass,
        )
        .expect("right");
        let mut out2 = crate::compare::ComparisonOut::default();
        crate::compare::compare_receipts(left, diff_manifest, &mut out2).expect("compare");
        assert!(!out2.same_manifest);
        assert!(!out2.comparable);

        let diff_action = crate::compare::VerifiedReceiptSummary::new(
            b"action-43",
            digest(1),
            digest(2),
            digest(3),
            Decision::Pass,
        )
        .expect("right");
        let mut out3 = crate::compare::ComparisonOut::default();
        crate::compare::compare_receipts(left, diff_action, &mut out3).expect("compare");
        assert!(!out3.comparable);
    }
}
