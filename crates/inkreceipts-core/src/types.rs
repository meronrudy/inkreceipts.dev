use crate::error::{Error, ErrorKind, Result};

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd, Hash)]
pub struct Sha256Digest(pub [u8; 32]);

impl Sha256Digest {
    pub const ZERO: Self = Self([0; 32]);

    pub const fn as_bytes(&self) -> &[u8; 32] {
        &self.0
    }

    pub const fn from_array(bytes: [u8; 32]) -> Self {
        Self(bytes)
    }

    pub fn is_zero(&self) -> bool {
        self.0.iter().all(|byte| *byte == 0)
    }

    pub fn validate_non_zero(&self, context: &'static str) -> Result<()> {
        if self.is_zero() {
            return Err(Error::new(ErrorKind::InvalidDigest, context));
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Ed25519PublicKey(pub [u8; 32]);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Ed25519Signature(pub [u8; 64]);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct TimestampUtc {
    pub unix_seconds: i64,
    pub nanos: u32,
}

impl TimestampUtc {
    pub fn new(unix_seconds: i64, nanos: u32) -> Result<Self> {
        let timestamp = Self {
            unix_seconds,
            nanos,
        };
        timestamp.validate()?;
        Ok(timestamp)
    }

    pub fn validate(&self) -> Result<()> {
        if self.nanos >= 1_000_000_000 {
            return Err(Error::new(
                ErrorKind::Bounds,
                "timestamp nanoseconds must be less than 1_000_000_000",
            ));
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BoundedBytes<'a, const N: usize> {
    bytes: &'a [u8],
}

impl<'a, const N: usize> BoundedBytes<'a, N> {
    pub fn new(bytes: &'a [u8]) -> Result<Self> {
        if bytes.is_empty() {
            return Err(Error::new(
                ErrorKind::MissingField,
                "bounded bytes cannot be empty",
            ));
        }
        if bytes.len() > N {
            return Err(Error::new(
                ErrorKind::Bounds,
                "bounded bytes exceed configured limit",
            ));
        }
        if bytes.iter().any(|byte| !matches!(*byte, 0x20..=0x7e)) {
            return Err(Error::new(
                ErrorKind::InvalidByte,
                "bounded bytes must be printable ascii",
            ));
        }
        Ok(Self { bytes })
    }

    pub const fn as_bytes(&self) -> &'a [u8] {
        self.bytes
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Decision {
    Pass,
    Warn,
    Fail,
}

impl Decision {
    pub const fn rank(self) -> u8 {
        match self {
            Self::Pass => 0,
            Self::Warn => 1,
            Self::Fail => 2,
        }
    }

    pub fn combine(self, other: Self) -> Self {
        if other.rank() > self.rank() {
            other
        } else {
            self
        }
    }
}
