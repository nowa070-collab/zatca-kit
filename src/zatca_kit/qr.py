"""ZATCA Phase 1 QR code payload: TLV (Tag-Length-Value) encoded, then Base64."""
from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

TAG_SELLER_NAME = 1
TAG_VAT_NUMBER = 2
TAG_TIMESTAMP = 3
TAG_TOTAL_WITH_VAT = 4
TAG_VAT_TOTAL = 5


@dataclass(frozen=True)
class QRData:
    seller_name: str
    vat_number: str
    timestamp: str
    total_with_vat: str
    vat_total: str


def _tlv(tag: int, value: str) -> bytes:
    raw = value.encode("utf-8")
    if len(raw) > 255:
        raise ValueError(f"TLV value for tag {tag} exceeds 255 bytes")
    return bytes([tag, len(raw)]) + raw


def _fmt_amount(v: Decimal | float | int | str) -> str:
    return f"{Decimal(str(v)).quantize(Decimal('0.01'))}"


def _fmt_time(ts: datetime | str) -> str:
    if isinstance(ts, str):
        return ts
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def encode_qr(seller_name: str, vat_number: str, timestamp: datetime | str,
              total_with_vat, vat_total) -> str:
    """Return the Base64 TLV string to embed in a simplified tax invoice QR code."""
    if not seller_name:
        raise ValueError("seller_name is required")
    payload = b"".join([
        _tlv(TAG_SELLER_NAME, seller_name),
        _tlv(TAG_VAT_NUMBER, vat_number),
        _tlv(TAG_TIMESTAMP, _fmt_time(timestamp)),
        _tlv(TAG_TOTAL_WITH_VAT, _fmt_amount(total_with_vat)),
        _tlv(TAG_VAT_TOTAL, _fmt_amount(vat_total)),
    ])
    return base64.b64encode(payload).decode("ascii")


def decode_qr(b64: str) -> QRData:
    """Decode a Base64 TLV QR payload back into its fields."""
    data = base64.b64decode(b64)
    fields: dict[int, str] = {}
    i = 0
    while i < len(data):
        if i + 2 > len(data):
            raise ValueError("Truncated TLV header")
        tag, length = data[i], data[i + 1]
        i += 2
        if i + length > len(data):
            raise ValueError(f"Truncated TLV value for tag {tag}")
        fields[tag] = data[i:i + length].decode("utf-8")
        i += length
    try:
        return QRData(fields[1], fields[2], fields[3], fields[4], fields[5])
    except KeyError as e:
        raise ValueError(f"Missing required tag {e.args[0]}") from None
