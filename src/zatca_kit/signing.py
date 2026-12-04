"""Phase 2 signing helpers.

This module provides cryptographic building blocks for local testing. Full ZATCA
compliance still requires validating the complete document with the official SDK.
"""

from __future__ import annotations

import base64
import hashlib
import xml.etree.ElementTree as ET

DS = "http://www.w3.org/2000/09/xmldsig#"
ET.register_namespace("ds", DS)


def _canonicalize(xml: str | bytes) -> bytes:
    """Return canonical XML bytes using the stdlib C14N implementation."""
    text = xml.decode("utf-8") if isinstance(xml, bytes) else xml
    return ET.canonicalize(text, with_comments=False).encode("utf-8")


def invoice_hash(xml: str | bytes) -> str:
    """Return a Base64 SHA-256 digest of the canonical XML document.

    ZATCA's final hash procedure excludes selected signature/extension nodes.
    Callers should pass the unsigned invoice or use the official SDK for the
    final compliance hash.
    """
    return base64.b64encode(hashlib.sha256(_canonicalize(xml)).digest()).decode("ascii")


def sign_xml(
    xml: str, private_key_pem: str | bytes, certificate_pem: str | bytes
) -> str:
    """Add an enveloped XML-DSig RSA-SHA256 signature.

    ``cryptography`` is intentionally optional at runtime. Install the
    ``integration`` extra to use this function. The result is a useful local
    signing artifact, not a claim that every ZATCA XAdES/UBL rule is satisfied.
    """
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError(
            "Install the integration extra to use XML signing: "
            "python -m pip install -e '.[integration]'"
        ) from exc

    key_bytes = (
        private_key_pem.encode()
        if isinstance(private_key_pem, str)
        else private_key_pem
    )
    cert_bytes = (
        certificate_pem.encode()
        if isinstance(certificate_pem, str)
        else certificate_pem
    )
    private_key = serialization.load_pem_private_key(key_bytes, password=None)
    certificate = x509.load_pem_x509_certificate(cert_bytes)

    root = ET.fromstring(xml)
    unsigned = ET.tostring(root, encoding="unicode")
    digest = invoice_hash(unsigned)

    signed_info = ET.Element(f"{{{DS}}}SignedInfo")
    ET.SubElement(
        signed_info,
        f"{{{DS}}}CanonicalizationMethod",
        Algorithm="http://www.w3.org/2006/12/xml-c14n11",
    )
    ET.SubElement(
        signed_info,
        f"{{{DS}}}SignatureMethod",
        Algorithm="http://www.w3.org/2001/04/xmldsig-more#rsa-sha256",
    )
    reference = ET.SubElement(signed_info, f"{{{DS}}}Reference", URI="")
    transforms = ET.SubElement(reference, f"{{{DS}}}Transforms")
    ET.SubElement(
        transforms,
        f"{{{DS}}}Transform",
        Algorithm="http://www.w3.org/2000/09/xmldsig#enveloped-signature",
    )
    ET.SubElement(
        transforms,
        f"{{{DS}}}Transform",
        Algorithm="http://www.w3.org/2006/12/xml-c14n11",
    )
    ET.SubElement(
        reference,
        f"{{{DS}}}DigestMethod",
        Algorithm="http://www.w3.org/2001/04/xmlenc#sha256",
    )
    ET.SubElement(reference, f"{{{DS}}}DigestValue").text = digest

    signed_info_bytes = _canonicalize(ET.tostring(signed_info, encoding="unicode"))
    signature_value = private_key.sign(
        signed_info_bytes,
        padding.PKCS1v15(),
        hashes.SHA256(),
    )

    signature = ET.Element(f"{{{DS}}}Signature")
    signature.append(signed_info)
    ET.SubElement(signature, f"{{{DS}}}SignatureValue").text = base64.b64encode(
        signature_value
    ).decode("ascii")
    key_info = ET.SubElement(signature, f"{{{DS}}}KeyInfo")
    x509_data = ET.SubElement(key_info, f"{{{DS}}}X509Data")
    ET.SubElement(x509_data, f"{{{DS}}}X509Certificate").text = base64.b64encode(
        certificate.public_bytes(serialization.Encoding.DER)
    ).decode("ascii")
    root.append(signature)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)
