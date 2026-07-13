#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum DomainTag {
    ReceiptCoreV1,
    ModelWaistV1,
    PolicyCoreV1,
}

impl DomainTag {
    pub const fn as_bytes(self) -> &'static [u8] {
        match self {
            Self::ReceiptCoreV1 => b"INK-RECEIPT-CORE-V1",
            Self::ModelWaistV1 => b"INK-MODEL-WAIST-V1",
            Self::PolicyCoreV1 => b"INK-POLICY-CORE-V1",
        }
    }
}
