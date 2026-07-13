from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .. import _core
from ..constants import DEFAULT_ENVIRONMENT, DEFAULT_SIGNING_PURPOSE
from ..models import InkReceipt, Signature, TrustLevel
from .canonical import canonicalize, payload_digest
from .keys import _b64decode, _b64encode, ensure_key_record, generate_key_record


class Signer(Protocol):
    def key_id(self) -> str: ...
    def sign(self, payload: bytes) -> Signature: ...
    def sign_receipt(self, receipt: InkReceipt) -> InkReceipt: ...


class BaseSigner:
    def sign(self, payload: bytes) -> Signature:
        raise NotImplementedError

    def sign_receipt(self, receipt: InkReceipt) -> InkReceipt:
        if hasattr(self, "_record_for_native_signing"):
            record = getattr(self, "_record_for_native_signing")()
            signed_json = _core.sign_receipt(
                receipt.to_json_str(),
                json.dumps(record, ensure_ascii=False, separators=(",", ":")),
            )
            return InkReceipt.model_validate_json(signed_json)
        payload = receipt.signable_payload()
        payload_bytes = canonicalize(payload)
        signature = self.sign(payload_bytes)
        integrity = receipt.integrity.model_copy(
            update={
                "payload_sha256": payload_digest(payload),
                "signature": signature,
                "signed_payload": payload,
            }
        )
        return receipt.model_copy(update={"integrity": integrity})


class EphemeralSigner(BaseSigner):
    def __init__(self, *, organization_id: str = "local-development", environment: str = DEFAULT_ENVIRONMENT):
        self.record = generate_key_record(organization_id=organization_id, environment=environment)

    def key_id(self) -> str:
        return str(self.record["key_id"])

    def _record_for_native_signing(self) -> dict[str, Any]:
        return self.record

    def sign(self, payload: bytes) -> Signature:
        private_key = Ed25519PrivateKey.from_private_bytes(_b64decode(str(self.record["private_key"])))
        signature = private_key.sign(payload)
        return Signature(
            key_id=str(self.record["key_id"]),
            organization_id=str(self.record["organization_id"]),
            environment=str(self.record["environment"]),
            purpose=str(self.record["purpose"]),
            issued_at=datetime.now(UTC),
            trust_level=TrustLevel.DEVELOPMENT,
            public_key=str(self.record["public_key"]),
            value=_b64encode(signature),
        )


class FileSigner(BaseSigner):
    def __init__(self, path: str | os.PathLike[str] | None = None, *, allow_insecure: bool = False):
        normalized_path = Path(path) if path is not None else None
        self.record, self.path = ensure_key_record(normalized_path)
        self.allow_insecure = allow_insecure

    def key_id(self) -> str:
        return str(self.record["key_id"])

    def _record_for_native_signing(self) -> dict[str, Any]:
        if str(self.record.get("environment", DEFAULT_ENVIRONMENT)) != DEFAULT_ENVIRONMENT and not self.allow_insecure:
            raise ValueError("file signers outside development require --allow-insecure-development-key")
        return self.record

    def sign(self, payload: bytes) -> Signature:
        if str(self.record.get("environment", DEFAULT_ENVIRONMENT)) != DEFAULT_ENVIRONMENT and not self.allow_insecure:
            raise ValueError("file signers outside development require --allow-insecure-development-key")
        private_key = Ed25519PrivateKey.from_private_bytes(_b64decode(str(self.record["private_key"])))
        signature = private_key.sign(payload)
        return Signature(
            key_id=str(self.record["key_id"]),
            organization_id=str(self.record.get("organization_id", "local-development")),
            environment=str(self.record.get("environment", DEFAULT_ENVIRONMENT)),
            purpose=str(self.record.get("purpose", DEFAULT_SIGNING_PURPOSE)),
            issued_at=datetime.now(UTC),
            trust_level=TrustLevel(str(self.record.get("trust_level", TrustLevel.DEVELOPMENT.value))),
            public_key=str(self.record["public_key"]),
            value=_b64encode(signature),
        )


class EnvironmentSigner(BaseSigner):
    def __init__(
        self,
        *,
        private_key_env: str = "INKRECEIPTS_PRIVATE_KEY",
        public_key_env: str = "INKRECEIPTS_PUBLIC_KEY",
        key_id_env: str = "INKRECEIPTS_KEY_ID",
        organization_env: str = "INKRECEIPTS_ORGANIZATION_ID",
        environment_env: str = "INKRECEIPTS_SIGNING_ENVIRONMENT",
        trust_level_env: str = "INKRECEIPTS_TRUST_LEVEL",
    ):
        self.private_key = os.environ[private_key_env]
        self.public_key = os.environ[public_key_env]
        self.key_id_value = os.environ[key_id_env]
        self.organization_id = os.environ.get(organization_env)
        self.environment = os.environ.get(environment_env, DEFAULT_ENVIRONMENT)
        self.trust_level = TrustLevel(os.environ.get(trust_level_env, TrustLevel.DEVELOPMENT.value))
        self.record = {
            "key_id": self.key_id_value,
            "organization_id": self.organization_id,
            "environment": self.environment,
            "purpose": DEFAULT_SIGNING_PURPOSE,
            "trust_level": self.trust_level.value,
            "private_key": self.private_key,
            "public_key": self.public_key,
        }

    def key_id(self) -> str:
        return self.key_id_value

    def _record_for_native_signing(self) -> dict[str, Any]:
        return self.record

    def sign(self, payload: bytes) -> Signature:
        private_key = Ed25519PrivateKey.from_private_bytes(_b64decode(self.private_key))
        signature = private_key.sign(payload)
        return Signature(
            key_id=self.key_id_value,
            organization_id=self.organization_id,
            environment=self.environment,
            purpose=DEFAULT_SIGNING_PURPOSE,
            issued_at=datetime.now(UTC),
            trust_level=self.trust_level,
            public_key=self.public_key,
            value=_b64encode(signature),
        )


class RecordedSigner(BaseSigner):
    def __init__(self, record: dict[str, Any], *, issued_at: datetime | None = None):
        self.record = record
        self.issued_at = issued_at or datetime.now(UTC)

    def key_id(self) -> str:
        return str(self.record["key_id"])

    def _record_for_native_signing(self) -> dict[str, Any]:
        return self.record

    def sign(self, payload: bytes) -> Signature:
        private_key = Ed25519PrivateKey.from_private_bytes(_b64decode(str(self.record["private_key"])))
        signature = private_key.sign(payload)
        return Signature(
            key_id=str(self.record["key_id"]),
            organization_id=str(self.record.get("organization_id", "local-development")),
            environment=str(self.record.get("environment", DEFAULT_ENVIRONMENT)),
            purpose=str(self.record.get("purpose", DEFAULT_SIGNING_PURPOSE)),
            issued_at=self.issued_at,
            trust_level=TrustLevel(str(self.record.get("trust_level", TrustLevel.DEVELOPMENT.value))),
            public_key=str(self.record["public_key"]),
            value=_b64encode(signature),
        )


class AWSKMSSigner(BaseSigner):
    def key_id(self) -> str:
        raise NotImplementedError("AWS KMS signer is out of scope for v0.5")

    def sign(self, payload: bytes) -> Signature:
        raise NotImplementedError("AWS KMS signer is out of scope for v0.5")


class AzureKeyVaultSigner(BaseSigner):
    def key_id(self) -> str:
        raise NotImplementedError("Azure Key Vault signer is out of scope for v0.5")

    def sign(self, payload: bytes) -> Signature:
        raise NotImplementedError("Azure Key Vault signer is out of scope for v0.5")


class GoogleCloudKMSSigner(BaseSigner):
    def key_id(self) -> str:
        raise NotImplementedError("Google Cloud KMS signer is out of scope for v0.5")

    def sign(self, payload: bytes) -> Signature:
        raise NotImplementedError("Google Cloud KMS signer is out of scope for v0.5")


class PKCS11Signer(BaseSigner):
    def key_id(self) -> str:
        raise NotImplementedError("PKCS#11 signer is out of scope for v0.5")

    def sign(self, payload: bytes) -> Signature:
        raise NotImplementedError("PKCS#11 signer is out of scope for v0.5")


def resolve_signer(signer: Any = None) -> Signer:
    if signer is None:
        return FileSigner()
    if isinstance(
        signer,
        (
            EphemeralSigner,
            FileSigner,
            EnvironmentSigner,
            RecordedSigner,
            AWSKMSSigner,
            AzureKeyVaultSigner,
            GoogleCloudKMSSigner,
            PKCS11Signer,
        ),
    ):
        return signer
    if signer == "ephemeral":
        return EphemeralSigner()
    if signer == "environment":
        return EnvironmentSigner()
    if signer == "file":
        return FileSigner()
    raise TypeError("Unsupported signer")
