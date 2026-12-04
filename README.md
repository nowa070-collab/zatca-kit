# zatca-kit

Lightweight, dependency-free Python tools for **Saudi ZATCA (Fatoora) e-invoicing**.

[العربية ↓](#بالعربية)

## Features

- **Phase 1 QR codes** – TLV + Base64 encoding/decoding (seller name, VAT number, timestamp, total, VAT), with full Arabic (UTF-8) support.
- **VAT calculation** – `Decimal`-based line and invoice totals, discounts, and per-rate VAT breakdown (15% default).
- **VAT number validation** – 15 digits, starting and ending with `3`.
- **UBL 2.1 XML** – unsigned invoice skeleton following the ZATCA data model (simplified B2C and standard B2B).
- **Credit & debit notes** – type codes 381/383 with billing reference and reason.
- **Phase 2 building blocks** – canonical SHA-256 invoice hash, optional RSA XML-DSig helper, and a configurable FATOORA Reporting/Clearance client.
- Zero runtime dependencies, Python 3.10+.

## Install

```bash
pip install git+https://github.com/nowa070-collab/zatca-kit
```

## Usage

```python
from zatca_kit import Invoice, LineItem, Seller, to_ubl_xml

inv = Invoice(
    number="INV-001",
    seller=Seller("شركة المثال", "310122393500003", city="Dammam"),
    items=[LineItem("Coffee", 2, "10.00"), LineItem("Cake", 1, "7.50")],
)

print(inv.total_including_vat)  # 31.63
print(inv.qr_code())            # Base64 TLV string -> render with any QR library
print(to_ubl_xml(inv))          # UBL 2.1 XML
```

The optional integration extra enables local signing tests and the configurable
FATOORA client:

```bash
python -m pip install -e ".[dev,integration]"
```

Set `ZATCA_BASE_URL`, `ZATCA_USERNAME`, and `ZATCA_PASSWORD` from protected
Sandbox secrets. `ZATCA_REPORTING_PATH` and `ZATCA_CLEARANCE_PATH` can be
overridden when the current Developer Portal Swagger changes; do not put
credentials in source files. The client defaults to the documented v2 paths
`/invoices/reporting/single` and `/invoices/clearance/single` and sends an
`invoiceHash`, `uuid`, and Base64-encoded invoice payload.

Credit note referencing an original invoice:

```python
note = Invoice(
    number="CN-001", seller=inv.seller, items=[LineItem("Coffee", 1, "10.00")],
    doc_type="credit_note", billing_reference="INV-001", reason="Returned item",
)
```

Decode an existing QR payload:

```python
from zatca_kit import decode_qr
print(decode_qr("AQ..."))
```

## Development and releases

Create a development environment and run the same checks used by CI:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m black --check .
python -m flake8 src tests
python -m pytest -q -m "not integration"
```

Publishing is driven by `.github/workflows/release.yml` after a GitHub Release is published. It builds the distributions once, checks them with `twine`, and publishes through PyPI Trusted Publishing (OIDC). Configure the PyPI trusted publisher for this repository and the GitHub `pypi` environment before creating a release. No PyPI token belongs in the repository.

The manual `.github/workflows/sandbox.yml` workflow is reserved for integration tests that use the GitHub `zatca-sandbox` environment. Store Sandbox-only values such as `ZATCA_BASE_URL`, `ZATCA_USERNAME`, `ZATCA_PASSWORD`, `ZATCA_AUTHENTICATION_CERTIFICATE`, `ZATCA_PRIVATE_KEY_PEM`, `ZATCA_CERTIFICATE_PEM`, and `ZATCA_TEST_VAT_NUMBER` as environment secrets. Never use production CSIDs or private keys in CI. The `configuration-smoke.yml` workflow uses the built-in `GITHUB_TOKEN` with `contents: read` only; it does not require a PAT.

## Roadmap

- [ ] Phase 2: XML canonicalization, invoice hash and cryptographic stamp
- [ ] CSR generation and onboarding helpers
- [ ] Clearance / reporting API client (sandbox & production)
- [x] Credit / debit notes (v0.2)
- [ ] PDF/A-3 with embedded XML
- [x] PyPI release workflow (Trusted Publishing)

Contributions are welcome – see [CONTRIBUTING.md](CONTRIBUTING.md).

> Disclaimer: not affiliated with ZATCA. Always verify output against the official ZATCA SDK and specifications before production use.

## License

MIT

---

## بالعربية

مكتبة بايثون خفيفة ومفتوحة المصدر لدعم **الفوترة الإلكترونية (فاتورة) في المملكة العربية السعودية** وفق متطلبات هيئة الزكاة والضريبة والجمارك.

- إنشاء وقراءة **رمز QR للمرحلة الأولى** (اسم البائع، الرقم الضريبي، التاريخ، الإجمالي، الضريبة) مع دعم كامل للعربية.
- حساب ضريبة القيمة المضافة بدقة (15%) مع الخصومات.
- التحقق من صحة الرقم الضريبي.
- إنشاء ملف XML بصيغة UBL 2.1.
- إشعارات دائنة ومدينة مرتبطة بالفاتورة الأصلية.

المساهمات مرحب بها. المكتبة غير تابعة لهيئة الزكاة، يرجى التحقق من المخرجات بأدوات الهيئة الرسمية قبل الاستخدام الفعلي.
