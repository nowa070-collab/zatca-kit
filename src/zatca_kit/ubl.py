"""Generate a UBL 2.1 XML skeleton aligned with the ZATCA e-invoice data model.

Note: this produces an unsigned document. Phase 2 (Integration) also requires
cryptographic stamping, hashing and clearance/reporting via ZATCA's APIs, which
are out of scope for v0.1.
"""
from __future__ import annotations

from datetime import timezone
import xml.etree.ElementTree as ET

from .invoice import Invoice

NS = {
    "": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}
for p, u in NS.items():
    ET.register_namespace(p, u)

CBC = "{%s}" % NS["cbc"]
CAC = "{%s}" % NS["cac"]


def _sub(parent, tag, text=None, **attrs):
    el = ET.SubElement(parent, tag, attrs)
    if text is not None:
        el.text = str(text)
    return el


def _party(parent, wrapper, name, vat=None, city="", country="SA", street="",
           building="", postal="", district=""):
    p = _sub(_sub(parent, CAC + wrapper), CAC + "Party")
    addr = _sub(p, CAC + "PostalAddress")
    if street:
        _sub(addr, CBC + "StreetName", street)
    if building:
        _sub(addr, CBC + "BuildingNumber", building)
    if district:
        _sub(addr, CBC + "CitySubdivisionName", district)
    if city:
        _sub(addr, CBC + "CityName", city)
    if postal:
        _sub(addr, CBC + "PostalZone", postal)
    _sub(_sub(addr, CAC + "Country"), CBC + "IdentificationCode", country)
    if vat:
        ts = _sub(p, CAC + "PartyTaxScheme")
        _sub(ts, CBC + "CompanyID", vat)
        _sub(_sub(ts, CAC + "TaxScheme"), CBC + "ID", "VAT")
    _sub(_sub(p, CAC + "PartyLegalEntity"), CBC + "RegistrationName", name)


def to_ubl_xml(inv: Invoice) -> str:
    root = ET.Element("{%s}Invoice" % NS[""])
    _sub(root, CBC + "ProfileID", "reporting:1.0")
    _sub(root, CBC + "ID", inv.number)
    _sub(root, CBC + "UUID", inv.uuid)
    dt = inv.issue_datetime.astimezone(timezone.utc)
    _sub(root, CBC + "IssueDate", dt.strftime("%Y-%m-%d"))
    _sub(root, CBC + "IssueTime", dt.strftime("%H:%M:%S"))
    # 388 = tax invoice; name code 0200000 = simplified, 0100000 = standard
    _sub(root, CBC + "InvoiceTypeCode", inv.type_code, name="0200000" if inv.simplified else "0100000")
    _sub(root, CBC + "DocumentCurrencyCode", inv.currency)
    _sub(root, CBC + "TaxCurrencyCode", inv.currency)
    if inv.billing_reference:
        br = _sub(_sub(root, CAC + "BillingReference"), CAC + "InvoiceDocumentReference")
        _sub(br, CBC + "ID", inv.billing_reference)

    s = inv.seller
    _party(root, "AccountingSupplierParty", s.name, s.vat_number, s.city, s.country_code,
           s.street, s.building_number, s.postal_code, s.district)
    if inv.buyer:
        b = inv.buyer
        _party(root, "AccountingCustomerParty", b.name, b.vat_number, b.city, b.country_code)

    if inv.reason:
        pm = _sub(root, CAC + "PaymentMeans")
        _sub(pm, CBC + "PaymentMeansCode", "10")
        _sub(pm, CBC + "InstructionNote", inv.reason)

    cur = {"currencyID": inv.currency}
    tt = _sub(root, CAC + "TaxTotal")
    _sub(tt, CBC + "TaxAmount", inv.vat_total, **cur)
    for rate, b in inv.vat_breakdown().items():
        sub = _sub(tt, CAC + "TaxSubtotal")
        _sub(sub, CBC + "TaxableAmount", b["taxable"], **cur)
        _sub(sub, CBC + "TaxAmount", b["vat"], **cur)
        cat = _sub(sub, CAC + "TaxCategory")
        _sub(cat, CBC + "ID", "S" if rate > 0 else "Z")
        _sub(cat, CBC + "Percent", f"{rate * 100:.2f}")
        _sub(_sub(cat, CAC + "TaxScheme"), CBC + "ID", "VAT")

    lmt = _sub(root, CAC + "LegalMonetaryTotal")
    _sub(lmt, CBC + "LineExtensionAmount", inv.total_excluding_vat, **cur)
    _sub(lmt, CBC + "TaxExclusiveAmount", inv.total_excluding_vat, **cur)
    _sub(lmt, CBC + "TaxInclusiveAmount", inv.total_including_vat, **cur)
    _sub(lmt, CBC + "PayableAmount", inv.total_including_vat, **cur)

    for n, item in enumerate(inv.items, 1):
        line = _sub(root, CAC + "InvoiceLine")
        _sub(line, CBC + "ID", n)
        _sub(line, CBC + "InvoicedQuantity", item.quantity, unitCode="PCE")
        _sub(line, CBC + "LineExtensionAmount", item.net_amount, **cur)
        ltt = _sub(line, CAC + "TaxTotal")
        _sub(ltt, CBC + "TaxAmount", item.vat_amount, **cur)
        _sub(ltt, CBC + "RoundingAmount", item.total_amount, **cur)
        it = _sub(line, CAC + "Item")
        _sub(it, CBC + "Name", item.name)
        ctc = _sub(it, CAC + "ClassifiedTaxCategory")
        _sub(ctc, CBC + "ID", "S" if item.vat_rate > 0 else "Z")
        _sub(ctc, CBC + "Percent", f"{item.vat_rate * 100:.2f}")
        _sub(_sub(ctc, CAC + "TaxScheme"), CBC + "ID", "VAT")
        _sub(_sub(line, CAC + "Price"), CBC + "PriceAmount", item.unit_price, **cur)

    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)
