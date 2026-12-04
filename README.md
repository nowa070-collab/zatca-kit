# zatca-kit

Lightweight, dependency-free Python tools for **Saudi ZATCA (Fatoora) e-invoicing**.

[العربية ↓](#بالعربية)

## Features

- **Phase 1 QR codes** – TLV + Base64 encoding/decoding (seller name, VAT number, timestamp, total, VAT), with full Arabic (UTF-8) support.
- **VAT calculation** – `Decimal`-based line and invoice totals, discounts, and per-rate VAT breakdown (15% default).
- **VAT number validation** – 15 digits, starting and ending with `3`.
- **UBL 2.1 XML** – unsigned invoice skeleton following the ZATCA data model (simplified B2C and standard B2B).
- **Credit & debit notes** – type codes 381/383 with billing reference and reason.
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

## Roadmap

- [ ] Phase 2: XML canonicalization, invoice hash and cryptographic stamp
- [ ] CSR generation and onboarding helpers
- [ ] Clearance / reporting API client (sandbox & production)
- [x] Credit / debit notes (v0.2)
- [ ] PDF/A-3 with embedded XML
- [ ] Publish to PyPI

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
