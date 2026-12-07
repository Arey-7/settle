import pytest

from app.parsing import ValidationError, normalize_phone, parse_amount


def test_parse_amount_accepts_positive_int():
    assert parse_amount(40) == 40


@pytest.mark.parametrize("bad", [0, -5, True, False, 20.5, 20.0, "20", None])
def test_parse_amount_rejects_bad_values(bad: object):
    with pytest.raises(ValidationError):
        parse_amount(bad)


@pytest.mark.parametrize(
    "raw",
    ["0700000000", "254700000000", "+254700000000", "0700 000 000"],
)
def test_normalize_phone_accepts_kenyan_formats(raw: str):
    assert normalize_phone(raw) == "254700000000"


@pytest.mark.parametrize(
    "raw",
    ["0110000000", "254110000000", "+254110000000", "0110 000 000"],
)
def test_normalize_phone_accepts_01_numbers(raw: str):
    assert normalize_phone(raw) == "254110000000"


@pytest.mark.parametrize(
    "bad",
    ["", "070000000", "07000000000", "0800000000", "0200000000", "255700000000", "07000000ab", 700000000, None],
)
def test_normalize_phone_rejects_bad_values(bad: object):
    with pytest.raises(ValidationError):
        normalize_phone(bad)
