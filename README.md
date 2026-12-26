# OrbitInvoice — verifiable Stellar invoices & tip links

Freelancers and small sellers who get paid in XLM have a boring problem:
a payment arrives, but which invoice was it for? OrbitInvoice binds every
invoice to a unique Stellar memo, hands the customer a SEP-7 style payment
URI, and lets the merchant verify settlement directly on Horizon —
destination + amount + memo must all match. No backend, no custody, no
database: the chain is the receipt.

Built for **Stellar Hacks: Full Orbit** (Dec 2026). Runs on Stellar
**testnet**; the demo client refuses mainnet URLs by design.

## Who it is for

- Freelancers invoicing clients in XLM who need proof of which bill was paid
- Creators with a tip jar who want each tip tied to a message/campaign
- Anyone who wants a payment link they can verify without trusting a screenshot

## How to run

Requires Python 3.10+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# One-command proof: creates two testnet accounts, funds them via
# Friendbot, issues an invoice, pays it, and verifies it on Horizon.
.venv/bin/python -m orbit_invoice demo
```

Expected output ends with `PAID verified: 12.5000000 XLM, tx <hash>` and
writes `demo-invoice.json`.

### Individual commands

```bash
# 1. Merchant creates an invoice (prints memo + payment URI)
.venv/bin/python -m orbit_invoice create \
  --to G...MERCHANT_PUBLIC_KEY --amount 12.5 --desc "Logo design"

# 2. Customer pays it (testnet secret via environment, never a CLI arg)
PAYER_SECRET=S... .venv/bin/python -m orbit_invoice pay --invoice invoice.json

# 3. Merchant verifies settlement on Horizon
.venv/bin/python -m orbit_invoice verify --invoice invoice.json
```

### Web verifier

`web/index.html` is a static page (no build step) that checks an invoice
against testnet Horizon from the browser. Open it directly or serve the
folder with `python3 -m http.server`.

### Tests (offline)

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest tests/ -q
```

## Proof it runs on Stellar testnet

A real demo run on 2026-12-21:

- Merchant: `GDFMSIKQFHTVVNTIK3NAOES5RIQDFVC53LDJ7ZUGAU72NO4VDOV5UAOJ`
- Customer: `GDWJXOOXTMBYMWWJTJMWXDY3YYGTT53EEUCESV3CX25GE45BT2OPNOWN`
- Invoice: 12.5 XLM, memo `oi-ffbd3f5b9c9b4a45`
- Settling transaction:
  [`3b0f6a824eb00b01b59bbb8a31fad0dac507678161f486bffdace852c3ca9bc4`](https://stellar.expert/explorer/testnet/tx/3b0f6a824eb00b01b59bbb8a31fad0dac507678161f486bffdace852c3ca9bc4)
- Merchant balance went 10000 → 10012.5 XLM; `verify` re-confirmed `PAID`
  from Horizon afterwards.

## How it works

1. `create_invoice` mints an invoice with a unique 19-char memo
   (`oi-` + 16 hex chars, inside Stellar's 28-byte MEMO_TEXT limit) and a
   `web+stellar:pay?...` URI carrying destination, amount and memo.
2. The customer pays with that memo attached (CLI `pay`, or any wallet
   that opens the URI).
3. `verify` pages the merchant's recent native payments on Horizon,
   resolves each transaction's memo, and settles the invoice only when
   destination, memo and amount (≥ invoiced) all match. Because memos are
   unique per invoice, one payment cannot settle two invoices, and a
   payment without the memo never counts — that is the anti-screenshot
   property.

## Honest status / limitations

- Testnet only in this submission; mainnet use would need the same code
  pointed at mainnet Horizon plus wallet signing (e.g. Freighter/Varial)
  instead of a raw secret key. The client currently *refuses* non-testnet
  URLs so demo keys can never move real funds.
- Native XLM only (no issued assets / stablecoins yet); the matching logic
  is asset-agnostic and would extend naturally.
- Verification scans the 50 most recent payments; a busy merchant would
  want cursor-based paging or a Horizon stream.
- Invoice expiry is recorded but not enforced during verification.

## Layout

```
orbit_invoice/core.py            invoice model, memo, URI, matching (pure)
orbit_invoice/stellar_client.py  testnet Horizon/Friendbot client
orbit_invoice/__main__.py        CLI: demo / create / pay / verify
web/index.html                   static browser verifier
tests/test_core.py               offline unit tests
```

## License

MIT — see `LICENSE`.
