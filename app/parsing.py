import re


class ValidationError(Exception):
    """Raised when client input is invalid. The message is safe to show the client."""


# 07XXXXXXXX / 01XXXXXXXX, with 0, 254 or +254 in front -> capture the 9 digits after the prefix.
PHONE_PATTERN = re.compile(r"^(?:\+254|254|0)([17]\d{8})$")


def parse_amount(value: object) -> int:
    # `type(...) is int` (not isinstance) rejects bool, because True is an int in Python.
    if type(value) is not int:
        raise ValidationError("amount must be a whole number of shillings")
    if value <= 0:
        raise ValidationError("amount must be greater than 0")
    return value


def normalize_phone(value: object) -> str:
    if not isinstance(value, str):
        raise ValidationError("phone must be a string")
    match = PHONE_PATTERN.match(value.replace(" ", ""))
    if match is None:
        raise ValidationError("phone must look like 07XXXXXXXX, 01XXXXXXXX or 254XXXXXXXXX")
    return "254" + match.group(1)


def parse_reference(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("reference must be a non-empty string")
    reference = value.strip()
    if len(reference) > 64:
        raise ValidationError("reference must be at most 64 characters")
    return reference


def parse_idempotency_key(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("Idempotency-Key header is required")
    key = value.strip()
    if len(key) > 255:
        raise ValidationError("Idempotency-Key must be at most 255 characters")
    return key
