"""Stellar testnet client: Friendbot funding, payment, verification.

Safety: this module refuses to talk to mainnet. The Horizon URL must be a
testnet URL and transactions are always signed for the testnet passphrase,
so a demo key can never move real funds.
"""
from __future__ import annotations

import time
import urllib.request
from datetime import datetime, timezone

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

from .core import Invoice, match_payment

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"


class TestnetClient:
    def __init__(self, horizon_url: str = HORIZON_TESTNET):
        if "testnet" not in horizon_url:
            raise ValueError("OrbitInvoice demo client is testnet-only")
        self.server = Server(horizon_url)

    def fund_with_friendbot(self, public_key: str) -> None:
        url = f"{FRIENDBOT}/?addr={public_key}"
        last_exc: Exception | None = None
        for attempt in range(4):
            req = urllib.request.Request(url, headers={"User-Agent": "OrbitInvoice/0.1"})
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    resp.read()
                return
            except Exception as exc:  # Friendbot is occasionally flaky
                last_exc = exc
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"Friendbot funding failed: {last_exc}")

    def balance_xlm(self, public_key: str) -> str:
        account = self.server.accounts().account_id(public_key).call()
        for bal in account["balances"]:
            if bal["asset_type"] == "native":
                return bal["balance"]
        return "0"

    def pay_invoice(self, payer_secret: str, invoice: Invoice) -> str:
        """Pay an invoice on testnet; returns the transaction hash."""
        payer = Keypair.from_secret(payer_secret)
        source = self.server.load_account(payer.public_key)
        tx = (
            TransactionBuilder(
                source_account=source,
                network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
                base_fee=100,
            )
            .append_payment_op(
                destination=invoice.destination,
                asset=Asset.native(),
                amount=invoice.amount_xlm,
            )
            .add_text_memo(invoice.memo)
            .set_timeout(300)
            .build()
        )
        tx.sign(payer)
        result = self.server.submit_transaction(tx)
        return result["hash"]

    def recent_payments(self, destination: str, limit: int = 50) -> list[dict]:
        """Recent native payments to `destination`, with memo resolved."""
        page = (
            self.server.payments()
            .for_account(destination)
            .order(desc=True)
            .limit(limit)
            .call()
        )
        out = []
        for rec in page["_embedded"]["records"]:
            if rec.get("type") != "payment" or rec.get("asset_type") != "native":
                continue
            tx = self.server.transactions().transaction(rec["transaction_hash"]).call()
            created = int(
                datetime.fromisoformat(
                    rec["created_at"].replace("Z", "+00:00")
                ).astimezone(timezone.utc).timestamp()
            )
            out.append({
                "to": rec["to"],
                "from": rec["from"],
                "amount": rec["amount"],
                "memo": tx.get("memo"),
                "tx_hash": rec["transaction_hash"],
                "created_at": created,
            })
        return out

    def verify_invoice(self, invoice: Invoice, retries: int = 10,
                       delay: float = 2.0) -> dict | None:
        """Poll Horizon until the settling payment appears (or give up)."""
        for _ in range(retries):
            hit = match_payment(invoice, self.recent_payments(invoice.destination))
            if hit:
                return hit
            time.sleep(delay)
        return None
