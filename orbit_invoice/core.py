"""Core invoice logic for OrbitInvoice (pure, offline-testable)."""
from __future__ import annotations

import hashlib
import secrets
import time
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

MEMO_MAX_BYTES = 28  # Stellar MEMO_TEXT limit


@dataclass
class Invoice:
    invoice_id: str
    destination: str          # Stellar public key (G...)
    amount_xlm: str           # decimal string, e.g. "12.5"
    description: str
    memo: str                 # unique MEMO_TEXT that binds payment -> invoice
    created_at: int           # unix seconds
    expires_at: int           # unix seconds, 0 = never

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Invoice":
        fields = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in fields})

    def is_expired(self, now: int | None = None) -> bool:
        if self.expires_at == 0:
            return False
        return (now or int(time.time())) > self.expires_at

    def payment_uri(self) -> str:
        """SEP-7 style payment request URI a wallet can open."""
        q = (
            f"destination={quote(self.destination)}"
            f"&amount={quote(self.amount_xlm)}"
            f"&memo={quote(self.memo)}&memo_type=MEMO_TEXT"
            f"&msg={quote(self.description[:100])}"
        )
        return f"web+stellar:pay?{q}"


def make_memo(invoice_id: str) -> str:
    """Short unique memo: 'oi-' + 16 hex chars of sha256(invoice_id+random)."""
    digest = hashlib.sha256(
        (invoice_id + secrets.token_hex(8)).encode()
    ).hexdigest()[:16]
    memo = f"oi-{digest}"
    assert len(memo.encode()) <= MEMO_MAX_BYTES
    return memo


def validate_amount(amount: str) -> str:
    try:
        value = Decimal(amount)
    except InvalidOperation as exc:
        raise ValueError(f"invalid amount: {amount!r}") from exc
    if value <= 0:
        raise ValueError("amount must be positive")
    if -value.as_tuple().exponent > 7:  # Stellar allows 7 decimal places
        raise ValueError("amount has more than 7 decimal places")
    return format(value.normalize(), "f")


def create_invoice(destination: str, amount_xlm: str, description: str,
                   ttl_seconds: int = 7 * 24 * 3600) -> Invoice:
    if not (destination.startswith("G") and len(destination) == 56):
        raise ValueError("destination must be a Stellar public key (G..., 56 chars)")
    now = int(time.time())
    invoice_id = "inv_" + secrets.token_hex(6)
    return Invoice(
        invoice_id=invoice_id,
        destination=destination,
        amount_xlm=validate_amount(amount_xlm),
        description=description,
        memo=make_memo(invoice_id),
        created_at=now,
        expires_at=now + ttl_seconds if ttl_seconds else 0,
    )


def match_payment(invoice: Invoice, payments: list[dict]) -> dict | None:
    """Return the first payment record that settles `invoice`, else None.

    Each payment dict: {to, amount, memo, tx_hash, created_at(unix)}.
    A payment settles the invoice iff destination, memo match exactly and
    amount >= invoiced amount. Memo uniqueness prevents one payment from
    settling two different invoices.
    """
    needed = Decimal(invoice.amount_xlm)
    for p in payments:
        if p.get("to") != invoice.destination:
            continue
        if p.get("memo") != invoice.memo:
            continue
        try:
            if Decimal(str(p.get("amount", "0"))) < needed:
                continue
        except InvalidOperation:
            continue
        return p
    return None
