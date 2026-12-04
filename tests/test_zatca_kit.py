from datetime import datetime, timezone
from decimal import Decimal
import xml.etree.ElementTree as ET

import pytest

from zatca_kit import (Invoice, LineItem, Seller, decode_qr, encode_qr,
                       is_valid_vat_number, to_ubl_xml)

VAT = "310122393500003"


def test_vat_validation():
    assert is_valid_vat_number(VAT)
    assert not is_valid_vat_number("123456789012345")
    assert not is_valid_vat_number("31012239350000")
    with pytest.raises(ValueError):
        Seller("X", "12345")


def test_qr_roundtrip_arabic():
    b64 = encode_qr("شركة المثال", VAT, "2026-12-04T10:00:00Z", 115, 15)
    d = decode_qr(b64)
    assert d.seller_name == "شركة المثال"
    assert d.vat_number == VAT
    assert d.total_with_vat == "115.00"
    assert d.vat_total == "15.00"


def test_qr_known_vector():
    # Bytes: tag, length, value
    b64 = encode_qr("A", VAT, "2026-01-01T00:00:00Z", "1.15", "0.15")
    import base64
    raw = base64.b64decode(b64)
    assert raw[:3] == b"\x01\x01A"
    assert raw[3:5] == bytes([2, 15])


def test_invoice_totals_and_xml():
    inv = Invoice(
        number="INV-001",
        seller=Seller("Example Co", VAT, city="Dammam"),
        items=[LineItem("Coffee", 2, "10.00"), LineItem("Cake", 1, "7.50", discount="0.50")],
        issue_datetime=datetime(2026, 12, 4, 10, tzinfo=timezone.utc),
    )
    assert inv.total_excluding_vat == Decimal("27.00")
    assert inv.vat_total == Decimal("4.05")
    assert inv.total_including_vat == Decimal("31.05")
    assert decode_qr(inv.qr_code()).total_with_vat == "31.05"
    root = ET.fromstring(to_ubl_xml(inv).split("?>", 1)[1])
    assert root.find(".//{*}PayableAmount").text == "31.05"
    assert len(root.findall("{*}InvoiceLine")) == 2


def test_empty_invoice_rejected():
    with pytest.raises(ValueError):
        Invoice(number="X", seller=Seller("A", VAT), items=[])


def _note(**kw):
    return Invoice(number="CN-001", seller=Seller("A", VAT), items=[LineItem("Refund", 1, "10")], **kw)


def test_credit_note_xml():
    inv = _note(doc_type="credit_note", billing_reference="INV-001", reason="Returned item")
    xml = to_ubl_xml(inv)
    root = ET.fromstring(xml.split("?>", 1)[1])
    assert root.find("{*}InvoiceTypeCode").text == "381"
    assert root.find(".//{*}InvoiceDocumentReference/{*}ID").text == "INV-001"
    assert root.find(".//{*}InstructionNote").text == "Returned item"


def test_debit_note_code():
    assert _note(doc_type="debit_note", billing_reference="INV-1", reason="Price change").type_code == "383"


def test_note_requires_reference():
    with pytest.raises(ValueError):
        _note(doc_type="credit_note")
    with pytest.raises(ValueError):
        _note(doc_type="receipt")
