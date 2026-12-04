"""zatca-kit: lightweight tools for Saudi ZATCA (Fatoora) e-invoicing."""

from .qr import encode_qr, decode_qr, QRData
from .validators import is_valid_vat_number, validate_vat_number
from .invoice import Invoice, LineItem, Seller, Buyer, VAT_RATE, DOC_TYPE_CODES
from .ubl import to_ubl_xml
from .signing import invoice_hash, sign_xml
from .fatoora import FatooraClient, FatooraConfig, FatooraResponse

__all__ = [
    "encode_qr",
    "decode_qr",
    "QRData",
    "is_valid_vat_number",
    "validate_vat_number",
    "Invoice",
    "LineItem",
    "Seller",
    "Buyer",
    "VAT_RATE",
    "DOC_TYPE_CODES",
    "to_ubl_xml",
    "invoice_hash",
    "sign_xml",
    "FatooraClient",
    "FatooraConfig",
    "FatooraResponse",
]
__version__ = "0.2.0"
