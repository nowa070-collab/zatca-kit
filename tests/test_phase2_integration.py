"""Local Phase 2 artifact tests; no network or credentials are used."""

from datetime import datetime, timezone
import base64
import xml.etree.ElementTree as ET

import pytest

from zatca_kit import (
    FatooraClient,
    FatooraConfig,
    Invoice,
    LineItem,
    Seller,
    decode_qr,
    invoice_hash,
    sign_xml,
    to_ubl_xml,
)

pytestmark = pytest.mark.integration
VAT = "310122393500003"
DS = "http://www.w3.org/2000/09/xmldsig#"


def _invoice():
    return Invoice(
        number="INV-INT-001",
        seller=Seller("Example Co", VAT, city="Dammam"),
        items=[LineItem("Coffee", 2, "10.00")],
        issue_datetime=datetime(2026, 12, 4, 10, tzinfo=timezone.utc),
        uuid="11111111-1111-4111-8111-111111111111",
    )


def _certificate_pair():
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "zatca-kit-test")]
    )
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime(2026, 1, 1, tzinfo=timezone.utc))
        .not_valid_after(datetime(2027, 1, 1, tzinfo=timezone.utc))
        .sign(key, hashes.SHA256())
    )
    key_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
    return key, key_pem, cert_pem


def test_phase2_xml_hash_signature_and_qr():
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding

    key, key_pem, cert_pem = _certificate_pair()
    unsigned = to_ubl_xml(_invoice())
    signed = sign_xml(unsigned, key_pem, cert_pem)
    root = ET.fromstring(signed)

    signature = root.find(f"{{{DS}}}Signature")
    assert signature is not None
    assert signature.find(f"{{{DS}}}SignatureValue").text
    assert invoice_hash(unsigned)

    signed_info = signature.find(f"{{{DS}}}SignedInfo")
    signature_value = base64.b64decode(signature.find(f"{{{DS}}}SignatureValue").text)
    canonical = ET.canonicalize(
        ET.tostring(signed_info, encoding="unicode"), with_comments=False
    ).encode()
    key.public_key().verify(
        signature_value,
        canonical,
        padding.PKCS1v15(),
        hashes.SHA256(),
    )

    qr = decode_qr(_invoice().qr_code())
    assert qr.vat_number == VAT
    assert qr.total_with_vat == "23.00"


def test_fatoora_payload_is_base64_and_uses_uuid():
    invoice = _invoice()
    xml = to_ubl_xml(invoice)
    client = FatooraClient(
        FatooraConfig(
            base_url="https://sandbox.zatca.gov.sa",
            username="dummy",
            password="dummy",
        )
    )
    payload = client.build_payload(xml, uuid=invoice.uuid)
    assert payload["uuid"] == invoice.uuid
    assert base64.b64decode(payload["invoice"]).decode() == xml
    assert payload["invoiceHash"] == invoice_hash(xml)
