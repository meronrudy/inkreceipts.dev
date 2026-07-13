use sha2::{Digest, Sha256};

use crate::domain::DomainTag;
use crate::types::Sha256Digest;

pub trait DigestSink {
    fn update(&mut self, bytes: &[u8]);
    fn finalize(self) -> Sha256Digest;
}

pub struct Sha256Sink(Sha256);

impl Sha256Sink {
    pub fn new(domain: DomainTag) -> Self {
        let mut hasher = Sha256::new();
        hasher.update(domain.as_bytes());
        Self(hasher)
    }
}

impl DigestSink for Sha256Sink {
    fn update(&mut self, bytes: &[u8]) {
        self.0.update(bytes);
    }

    fn finalize(self) -> Sha256Digest {
        let digest = self.0.finalize();
        let mut bytes = [0u8; 32];
        bytes.copy_from_slice(digest.as_slice());
        Sha256Digest(bytes)
    }
}

pub fn hash_bytes(domain: DomainTag, bytes: &[u8]) -> Sha256Digest {
    let mut sink = Sha256Sink::new(domain);
    sink.update(bytes);
    sink.finalize()
}

pub fn write_field(sink: &mut impl DigestSink, field_id: u16, value: &[u8]) {
    sink.update(&field_id.to_be_bytes());
    sink.update(&(value.len() as u32).to_be_bytes());
    sink.update(value);
}

pub fn write_optional_field(sink: &mut impl DigestSink, field_id: u16, value: Option<&[u8]>) {
    match value {
        Some(bytes) => write_field(sink, field_id, bytes),
        None => write_field(sink, field_id, &[]),
    }
}

pub fn write_bool(sink: &mut impl DigestSink, field_id: u16, value: bool) {
    write_field(sink, field_id, &[u8::from(value)]);
}

pub fn write_u8(sink: &mut impl DigestSink, field_id: u16, value: u8) {
    write_field(sink, field_id, &[value]);
}

pub fn write_u16(sink: &mut impl DigestSink, field_id: u16, value: u16) {
    write_field(sink, field_id, &value.to_be_bytes());
}

pub fn write_u32(sink: &mut impl DigestSink, field_id: u16, value: u32) {
    write_field(sink, field_id, &value.to_be_bytes());
}

pub fn write_u64(sink: &mut impl DigestSink, field_id: u16, value: u64) {
    write_field(sink, field_id, &value.to_be_bytes());
}

pub fn write_i64(sink: &mut impl DigestSink, field_id: u16, value: i64) {
    write_field(sink, field_id, &value.to_be_bytes());
}
