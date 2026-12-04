"""Invoice model with VAT calculation using Decimal arithmetic."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
import uuid as _uuid

from .qr import encode_qr
from .validators import validate_vat_number

VAT_RATE = Decimal("0.15")
# UNTDID 1001 codes used by ZATCA
DOC_TYPE_CODES = {"invoice": "388", "debit_note": "383", "credit_note": "381"}
_CENT = Decimal("0.01")


def _d(v) -> Decimal:
    return Decimal(str(v))


def _r(v: Decimal) -> Decimal:
    return v.quantize(_CENT, rounding=ROUND_HALF_UP)


@dataclass
class Seller:
    name: str
    vat_number: str
    street: str = ""
    building_number: str = ""
    city: str = ""
    postal_code: str = ""
    district: str = ""
    country_code: str = "SA"

    def __post_init__(self):
        self.vat_number = validate_vat_number(self.vat_number)


@dataclass
class Buyer:
    name: str
    vat_number: Optional[str] = None
    city: str = ""
    country_code: str = "SA"


@dataclass
class LineItem:
    name: str
    quantity: Decimal
    unit_price: Decimal  # excluding VAT
    vat_rate: Decimal = VAT_RATE
    discount: Decimal = Decimal("0")

    def __post_init__(self):
        self.quantity = _d(self.quantity)
        self.unit_price = _d(self.unit_price)
        self.vat_rate = _d(self.vat_rate)
        self.discount = _d(self.discount)
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if self.unit_price < 0 or self.discount < 0:
            raise ValueError("unit_price and discount must be non-negative")

    @property
    def net_amount(self) -> Decimal:
        return _r(self.quantity * self.unit_price - self.discount)

    @property
    def vat_amount(self) -> Decimal:
        return _r(self.net_amount * self.vat_rate)

    @property
    def total_amount(self) -> Decimal:
        return self.net_amount + self.vat_amount


@dataclass
class Invoice:
    number: str
    seller: Seller
    items: list[LineItem]
    buyer: Optional[Buyer] = None
    issue_datetime: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    currency: str = "SAR"
    uuid: str = field(default_factory=lambda: str(_uuid.uuid4()))
    simplified: bool = True  # B2C simplified tax invoice vs. B2B standard
    doc_type: str = "invoice"  # "invoice", "credit_note" or "debit_note"
    billing_reference: Optional[str] = None  # original invoice number (notes only)
    reason: Optional[str] = None  # reason for issuing a credit/debit note

    def __post_init__(self):
        if not self.items:
            raise ValueError("Invoice must contain at least one line item")
        if self.doc_type not in DOC_TYPE_CODES:
            raise ValueError(f"doc_type must be one of {sorted(DOC_TYPE_CODES)}")
        if self.doc_type != "invoice" and not (self.billing_reference and self.reason):
            raise ValueError("Credit and debit notes require billing_reference and reason")

    @property
    def type_code(self) -> str:
        return DOC_TYPE_CODES[self.doc_type]

    @property
    def total_excluding_vat(self) -> Decimal:
        return sum((i.net_amount for i in self.items), Decimal("0.00"))

    @property
    def vat_total(self) -> Decimal:
        return sum((i.vat_amount for i in self.items), Decimal("0.00"))

    @property
    def total_including_vat(self) -> Decimal:
        return self.total_excluding_vat + self.vat_total

    def vat_breakdown(self) -> dict[Decimal, dict[str, Decimal]]:
        out: dict[Decimal, dict[str, Decimal]] = {}
        for i in self.items:
            b = out.setdefault(i.vat_rate, {"taxable": Decimal("0.00"), "vat": Decimal("0.00")})
            b["taxable"] += i.net_amount
            b["vat"] += i.vat_amount
        return out

    def qr_code(self) -> str:
        """Phase 1 (Generation) TLV/Base64 QR payload."""
        return encode_qr(self.seller.name, self.seller.vat_number, self.issue_datetime,
                         self.total_including_vat, self.vat_total)
