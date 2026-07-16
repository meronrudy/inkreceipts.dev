use ed25519_dalek::{Signature, VerifyingKey};
use subtle::ConstantTimeEq;

use crate::error::{Error, ErrorKind, Result};
use crate::limits::MAX_KEY_ID_LEN;
use crate::policy::ReasonWriter;
use crate::receipt::ReceiptPayload;
use crate::signing::receipt_signing_digest;
use crate::types::{BoundedBytes, Decision, Ed25519PublicKey, Ed25519Signature};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TrustedIssuer<'a> {
    pub key_id: BoundedBytes<'a, MAX_KEY_ID_LEN>,
    pub public_key: Ed25519PublicKey,
}

impl<'a> TrustedIssuer<'a> {
    pub fn new(
        key_id: BoundedBytes<'a, MAX_KEY_ID_LEN>,
        public_key: Ed25519PublicKey,
    ) -> Result<Self> {
        let issuer = Self { key_id, public_key };
        issuer.validate()?;
        Ok(issuer)
    }

    pub fn validate(&self) -> Result<()> {
        VerifyingKey::from_bytes(&self.public_key.0)
            .map_err(|_| Error::new(ErrorKind::InvalidValue, "invalid ed25519 public key"))?;
        Ok(())
    }
}

#[derive(Debug)]
pub struct VerificationOut<'a> {
    pub decision: Decision,
    pub reasons: ReasonWriter<'a>,
    pub signature_valid: bool,
    pub issuer_trusted: bool,
}

pub fn verify_receipt<'a>(
    receipt: &ReceiptPayload<'a>,
    signature: Ed25519Signature,
    trust: TrustedIssuer<'a>,
    out: &mut VerificationOut<'a>,
) -> Result<()> {
    receipt.validate()?;
    trust.validate()?;
    if !bool::from(
        receipt.issuer.issuer_key_id.as_bytes().ct_eq(trust.key_id.as_bytes()),
    ) {
        return Err(Error::new(
            ErrorKind::InvalidValue,
            "trusted issuer key id does not match receipt issuer",
        ));
    }
    let digest = receipt_signing_digest(receipt)?;
    let public_key = VerifyingKey::from_bytes(&trust.public_key.0)
        .map_err(|_| Error::new(ErrorKind::InvalidValue, "invalid ed25519 public key"))?;
    let signature = Signature::from_bytes(&signature.0);
    public_key
        .verify_strict(digest.as_bytes(), &signature)
        .map_err(|_| Error::new(ErrorKind::InvalidSignature, "signature verification failed"))?;
    out.signature_valid = true;
    out.issuer_trusted = true;
    out.decision = receipt.decision;
    for reason in receipt.reasons.items {
        out.reasons.push(*reason)?;
    }
    Ok(())
}
