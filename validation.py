"""checks the stuff the user types, raises ValidationError with a message if its bad"""

import re

NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z '\-]*$")
PIN_PATTERN = re.compile(r"^\d{4}$")
AMOUNT_PATTERN = re.compile(r"^\d+(\.\d{1,2})?$")

MAX_NAME_LENGTH: int = 30
MAX_TRANSACTION_AMOUNT: float = 10_000.00


class ValidationError(ValueError):
    """error for bad input, message gets shown to the user"""


def validate_name(raw_text: str, field_label: str) -> str:
    """checks first or last name, letters spaces - and ' only, returns it capitalized"""
    name = raw_text.strip()
    if not name:
        raise ValidationError(f"{field_label} cannot be empty.")
    if len(name) > MAX_NAME_LENGTH:
        raise ValidationError(f"{field_label} must be {MAX_NAME_LENGTH} characters or fewer.")
    if not NAME_PATTERN.match(name):
        raise ValidationError(f"{field_label} can only contain letters, spaces, hyphens and apostrophes.")
    return name[0].upper() + name[1:]


def validate_pin(raw_text: str) -> str:
    """pin has to be 4 digits"""
    pin = raw_text.strip()
    if not PIN_PATTERN.match(pin):
        raise ValidationError("PIN must be exactly 4 digits.")
    return pin


def validate_new_pin(raw_pin: str, raw_confirmation: str) -> str:
    """for new accounts, pins have to match and cant be easy like 1111 or 1234"""
    pin = validate_pin(raw_pin)
    if len(set(pin)) == 1 or pin in ("1234", "4321"):
        raise ValidationError("PIN is too easy to guess. Avoid repeated or sequential digits.")
    if pin != raw_confirmation.strip():
        raise ValidationError("PINs do not match.")
    return pin


def validate_amount(raw_text: str, allow_zero: bool = False) -> float:
    """checks money amount like 25 or $1,250.50, max 2 decimals, allow_zero is for opening deposit"""
    cleaned = raw_text.strip().replace(",", "").removeprefix("$")
    if not cleaned:
        if allow_zero:
            return 0.0
        raise ValidationError("Please enter an amount.")
    if not AMOUNT_PATTERN.match(cleaned):
        raise ValidationError("Amount must be a number with up to 2 decimal places, e.g. 25 or 25.50.")
    amount = round(float(cleaned), 2)
    if amount == 0 and not allow_zero:
        raise ValidationError("Amount must be greater than $0.00.")
    if amount > MAX_TRANSACTION_AMOUNT:
        raise ValidationError(f"Amount cannot be more than ${MAX_TRANSACTION_AMOUNT:,.2f} per transaction.")
    return amount
