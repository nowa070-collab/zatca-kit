"""Validators for Saudi tax identifiers."""
import re

_VAT_RE = re.compile(r"^3\d{13}3$")


def is_valid_vat_number(vat: str) -> bool:
    """A Saudi VAT registration number is 15 digits, starting and ending with 3."""
    return bool(_VAT_RE.match(str(vat).strip()))


def validate_vat_number(vat: str) -> str:
    vat = str(vat).strip()
    if not is_valid_vat_number(vat):
        raise ValueError("Invalid Saudi VAT number: must be 15 digits starting and ending with 3")
    return vat
