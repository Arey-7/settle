import hashlib
import json


def request_fingerprint(*, phone: str, amount: int, reference: str) -> str:
    """SHA-256 of the validated fields, so equivalent requests get the same hash."""
    # sort_keys + fixed separators give one exact string for the same values.
    canonical = json.dumps(
        {"amount": amount, "phone": phone, "reference": reference},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
