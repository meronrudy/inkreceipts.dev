from __future__ import annotations

__version__ = "0.1.0"

SDK_NAME = "bankabil"
SDK_IMPORT_NAME = "bankabil"
LEGACY_IMPORT_NAME = "inkreceipts"
KERNEL_NAME = "TrustRustKernel"
LEGACY_SDK_NAME = "inkreceipts.dev"
CANONICAL_RECEIPT_KIND = "BankabilReceipt"
LEGACY_RECEIPT_KIND = "InkReceipt"
CANONICAL_LOOP_KIND = "BankabilLoop"
LEGACY_LOOP_KIND = "InkHolonomyLoop"
SIGNATURE_KIND = "BankabilReceiptSignature"
ACTIVATION_EVENT = "first_verified_consequential_action"
NETWORK_ACTIVATION_EVENT = "first_receipt_shared_with_external_party"
COMMERCIAL_ACTIVATION_EVENT = "first_institutionally_relied_upon_receipt"

SDK_THESIS = (
    "A consequential AI action can become a portable, independently verifiable "
    "institutional artifact with minimal developer effort."
)
