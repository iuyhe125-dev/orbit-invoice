import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orbit_invoice.core import create_invoice, match_payment, validate_amount

DEST = "G" + "A" * 55


def test_memo_fits_stellar_limit_and_is_unique():
    a = create_invoice(DEST, "5", "a")
    b = create_invoice(DEST, "5", "b")
    assert len(a.memo.encode()) <= 28
    assert a.memo != b.memo


def test_payment_uri_carries_memo():
    inv = create_invoice(DEST, "12.5", "logo")
    uri = inv.payment_uri()
    assert uri.startswith("web+stellar:pay?")
    assert inv.memo in uri and "amount=12.5" in uri


def test_amount_validation():
    assert validate_amount("12.5000000") == "12.5"
    for bad in ["0", "-1", "abc", "0.12345678"]:
        try:
            validate_amount(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} should be rejected")


def test_match_requires_destination_memo_and_amount():
    inv = create_invoice(DEST, "10", "x")
    good = {"to": DEST, "amount": "10.0000000", "memo": inv.memo, "tx_hash": "h1"}
    assert match_payment(inv, [good])["tx_hash"] == "h1"
    assert match_payment(inv, [{**good, "memo": "oi-other"}]) is None
    assert match_payment(inv, [{**good, "amount": "9.9999999"}]) is None
    assert match_payment(inv, [{**good, "to": "G" + "B" * 55}]) is None
    # overpayment settles
    assert match_payment(inv, [{**good, "amount": "11"}]) is not None
