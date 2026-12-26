"""OrbitInvoice CLI.

  python -m orbit_invoice demo                      # full testnet round-trip
  python -m orbit_invoice create --to G... --amount 5 --desc "Logo design"
  python -m orbit_invoice pay --invoice invoice.json   (secret via env PAYER_SECRET)
  python -m orbit_invoice verify --invoice invoice.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from stellar_sdk import Keypair

from .core import Invoice, create_invoice
from .stellar_client import TestnetClient


def _load_invoice(path: str) -> Invoice:
    with open(path, encoding="utf-8") as fh:
        return Invoice.from_dict(json.load(fh))


def cmd_create(args) -> int:
    inv = create_invoice(args.to, args.amount, args.desc)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(inv.to_dict(), fh, indent=2)
    print(f"Invoice {inv.invoice_id}: {inv.amount_xlm} XLM -> {inv.destination}")
    print(f"Memo (must be attached to the payment): {inv.memo}")
    print(f"Payment URI: {inv.payment_uri()}")
    print(f"Saved to {args.out}")
    return 0


def cmd_pay(args) -> int:
    secret = os.environ.get("PAYER_SECRET", "")
    if not secret:
        print("Set PAYER_SECRET (testnet secret key) in the environment.", file=sys.stderr)
        return 2
    inv = _load_invoice(args.invoice)
    tx_hash = TestnetClient().pay_invoice(secret, inv)
    print(f"Paid. Transaction hash: {tx_hash}")
    print(f"Explorer: https://stellar.expert/explorer/testnet/tx/{tx_hash}")
    return 0


def cmd_verify(args) -> int:
    inv = _load_invoice(args.invoice)
    hit = TestnetClient().verify_invoice(inv, retries=1)
    if hit:
        print(f"PAID: {hit['amount']} XLM from {hit['from']}")
        print(f"Transaction hash: {hit['tx_hash']}")
        return 0
    print("UNPAID: no matching payment found on testnet Horizon.")
    return 1


def cmd_demo(_args) -> int:
    """One-command proof: fund two testnet accounts, invoice, pay, verify."""
    client = TestnetClient()
    merchant = Keypair.random()
    customer = Keypair.random()
    print(f"Merchant: {merchant.public_key}")
    print(f"Customer: {customer.public_key}")
    print("Funding both accounts via Friendbot...")
    client.fund_with_friendbot(merchant.public_key)
    client.fund_with_friendbot(customer.public_key)
    print(f"Merchant balance: {client.balance_xlm(merchant.public_key)} XLM")

    inv = create_invoice(merchant.public_key, "12.5", "Demo: logo design")
    print(f"\nInvoice {inv.invoice_id}: {inv.amount_xlm} XLM, memo {inv.memo}")
    print(f"Payment URI: {inv.payment_uri()}")

    print("\nCustomer pays the invoice on testnet...")
    tx_hash = client.pay_invoice(customer.secret, inv)
    print(f"Transaction hash: {tx_hash}")
    print(f"Explorer: https://stellar.expert/explorer/testnet/tx/{tx_hash}")

    print("\nMerchant verifies on Horizon (destination + amount + memo)...")
    hit = client.verify_invoice(inv)
    if not hit:
        print("FAILED: payment not found")
        return 1
    print(f"PAID verified: {hit['amount']} XLM, tx {hit['tx_hash']}")
    print(f"Merchant balance now: {client.balance_xlm(merchant.public_key)} XLM")
    with open("demo-invoice.json", "w", encoding="utf-8") as fh:
        json.dump({**inv.to_dict(), "settled_tx_hash": hit["tx_hash"]}, fh, indent=2)
    print("Wrote demo-invoice.json")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="orbit_invoice", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("create", help="create an invoice JSON + payment URI")
    p.add_argument("--to", required=True, help="merchant Stellar public key")
    p.add_argument("--amount", required=True, help="amount in XLM, e.g. 12.5")
    p.add_argument("--desc", default="", help="what the invoice is for")
    p.add_argument("--out", default="invoice.json")
    p.set_defaults(func=cmd_create)

    p = sub.add_parser("pay", help="pay an invoice (testnet, PAYER_SECRET env)")
    p.add_argument("--invoice", default="invoice.json")
    p.set_defaults(func=cmd_pay)

    p = sub.add_parser("verify", help="check Horizon whether an invoice is paid")
    p.add_argument("--invoice", default="invoice.json")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("demo", help="full testnet round-trip in one command")
    p.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
