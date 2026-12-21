# OrbitInvoice

OrbitInvoice is an XLM invoice memo verifier built for Stellar Hacks: Full Orbit.

## What it does

An invoice is bound to a Stellar payment through its memo. OrbitInvoice verifies a payment by checking three-way alignment:

1. Destination account matches the invoice payee.
2. XLM amount matches the invoice total.
3. Memo matches the invoice identifier bound to that invoice.

Only when destination, amount, and memo all align is the invoice treated as paid.

## Stellar testnet proof

- Network: Stellar testnet
- Transaction hash: 3b0f6a824eb00b01b59bbb8a31fad0dac507678161f486bffdace852c3ca9bc4
- Explorer: https://stellar.expert/explorer/testnet/tx/3b0f6a824eb00b01b59bbb8a31fad0dac507678161f486bffdace852c3ca9bc4

## How to verify

1. Open the testnet transaction above or query it via Horizon testnet.
2. Compare payment destination, XLM amount, and memo against the invoice.
3. Confirm all three match before marking the invoice paid.

Tags: Stellar, payments, XLM, invoice, memo, verification
