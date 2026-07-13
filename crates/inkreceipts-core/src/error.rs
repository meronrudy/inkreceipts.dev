#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ErrorKind {
    Bounds,
    InvalidByte,
    InvalidValue,
    InvalidDigest,
    InvalidSignature,
    BufferTooSmall,
    MissingField,
    RuleIndexOutOfBounds,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Error {
    pub kind: ErrorKind,
    pub context: &'static str,
}

impl Error {
    pub const fn new(kind: ErrorKind, context: &'static str) -> Self {
        Self { kind, context }
    }
}

pub type Result<T> = core::result::Result<T, Error>;
