"""Opt-in live FATOORA Sandbox test.

Run only from the protected GitHub Environment with ZATCA_RUN_LIVE_TESTS=1.
"""

import os
from datetime import datetime, timezone

import pytest

from zatca_kit import FatooraClient, FatooraConfig, Invoice, LineItem, Seller, sign_xml
from zatca_kit.ubl import to_ubl_xml

pytestmark = pytest.mark.integration


def test_reporting_invoice_in_fatoora_sandbox():
    if os.getenv("ZATCA_RUN_LIVE_TESTS") != "1":
        pytest.skip("Live FATOORA tests require ZATCA_RUN_LIVE_TESTS=1")
    if not os.getenv("ZATCA_PRIVATE_KEY_PEM") or not os.getenv("ZATCA_CERTIFICATE_PEM"):
        pytest.skip("Sandbox signing material is not configured")

    invoice = Invoice(
        number="INV-SANDBOX-001",
        seller=Seller("Sandbox Example", os.environ["ZATCA_TEST_VAT_NUMBER"]),
        items=[LineItem("Sandbox item", 1, "10.00")],
        issue_datetime=datetime.now(timezone.utc),
    )
    signed_xml = sign_xml(
        to_ubl_xml(invoice),
        os.environ["ZATCA_PRIVATE_KEY_PEM"],
        os.environ["ZATCA_CERTIFICATE_PEM"],
    )
    result = FatooraClient(FatooraConfig.from_env()).submit_invoice(
        invoice,
        mode=(
            "reporting"
            if os.getenv("ZATCA_MODE", "reporting") == "reporting"
            else "clearance"
        ),
        signed_xml=signed_xml,
    )

    assert result.status_code in {200, 202, 303}, result.body
    assert result.request_id or isinstance(result.body, dict)
