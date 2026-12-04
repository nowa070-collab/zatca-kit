"""Small, configurable FATOORA Integration Sandbox client.

Endpoint paths and credentials are configuration, not hard-coded secrets. The
exact current Swagger contract remains authoritative for production use.
"""

from __future__ import annotations

import base64
import json
import os
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal

from .signing import invoice_hash
from .ubl import to_ubl_xml

SubmissionMode = Literal["reporting", "clearance"]


@dataclass(frozen=True)
class FatooraConfig:
    base_url: str
    username: str
    password: str
    authentication_certificate: str | None = None
    accept_language: str = "en"
    reporting_path: str = "/invoices/reporting/single"
    clearance_path: str = "/invoices/clearance/single"
    api_version: str = "V2"
    timeout: float = 30.0
    verify_tls: bool = True

    @classmethod
    def from_env(cls) -> "FatooraConfig":
        required = ("ZATCA_BASE_URL", "ZATCA_USERNAME", "ZATCA_PASSWORD")
        missing = [name for name in required if not os.getenv(name)]
        if missing:
            raise ValueError("Missing FATOORA configuration: " + ", ".join(missing))
        return cls(
            base_url=os.environ["ZATCA_BASE_URL"].rstrip("/"),
            username=os.environ["ZATCA_USERNAME"],
            password=os.environ["ZATCA_PASSWORD"],
            authentication_certificate=os.getenv("ZATCA_AUTHENTICATION_CERTIFICATE"),
            accept_language=os.getenv("ZATCA_ACCEPT_LANGUAGE", "en"),
            reporting_path=os.getenv(
                "ZATCA_REPORTING_PATH", "/invoices/reporting/single"
            ),
            clearance_path=os.getenv(
                "ZATCA_CLEARANCE_PATH", "/invoices/clearance/single"
            ),
            api_version=os.getenv("ZATCA_API_VERSION", "V2"),
            timeout=float(os.getenv("ZATCA_TIMEOUT", "30")),
        )

    def url(self, path: str) -> str:
        return f"{self.base_url}/{self.api_version.strip('/')}/{path.lstrip('/')}"


@dataclass(frozen=True)
class FatooraResponse:
    status_code: int
    body: dict[str, Any] | str
    request_id: str | None


class FatooraClient:
    def __init__(self, config: FatooraConfig):
        self.config = config

    def build_payload(self, xml: str, *, uuid: str) -> dict[str, str]:
        """Build the documented invoiceHash/uuid/invoice request fields."""
        return {
            "invoiceHash": invoice_hash(xml),
            "uuid": uuid,
            "invoice": base64.b64encode(xml.encode("utf-8")).decode("ascii"),
        }

    def submit_invoice(
        self,
        invoice,
        *,
        mode: SubmissionMode,
        signed_xml: str | None = None,
    ) -> FatooraResponse:
        xml = signed_xml or to_ubl_xml(invoice)
        payload = self.build_payload(xml, uuid=invoice.uuid)
        path = (
            self.config.reporting_path
            if mode == "reporting"
            else self.config.clearance_path
        )
        return self._post(path, payload)

    def _post(self, path: str, payload: dict[str, str]) -> FatooraResponse:
        credentials = f"{self.config.username}:{self.config.password}".encode()
        headers = {
            "Accept": "application/json",
            "Accept-Language": self.config.accept_language,
            "Authorization": "Basic " + base64.b64encode(credentials).decode("ascii"),
            "Content-Type": "application/json",
        }
        if self.config.authentication_certificate:
            headers["authentication-certificate"] = (
                self.config.authentication_certificate
            )
        request = urllib.request.Request(
            self.config.url(path),
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        context = (
            ssl.create_default_context()
            if self.config.verify_tls
            else ssl._create_unverified_context()
        )
        try:
            with urllib.request.urlopen(
                request, timeout=self.config.timeout, context=context
            ) as response:
                raw = response.read().decode("utf-8")
                body = _decode_body(raw)
                return FatooraResponse(
                    response.status, body, _request_id(response.headers, body)
                )
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            body = _decode_body(raw)
            return FatooraResponse(exc.code, body, _request_id(exc.headers, body))


def _decode_body(raw: str) -> dict[str, Any] | str:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return raw
    return value if isinstance(value, dict) else {"value": value}


def _request_id(headers, body) -> str | None:
    for name in ("request-id", "x-request-id", "requestId"):
        value = headers.get(name)
        if value:
            return value
    if isinstance(body, dict):
        for key in ("requestId", "request_id", "uuid"):
            if body.get(key):
                return str(body[key])
    return None
