# exact-stake-gross-up

Land a stake on the **exact round number you meant, net of fees** —
and prove it afterwards by re-reading the position instead of trusting
the send.

Stakers think in round targets: *exactly 100 staked*. Then reality
takes its cuts — a vault deposit fee, an exchange withdrawal fee, a
protocol minimum — and the position reads back 97.26 or 98.00. This
tool encodes the two-step discipline that fixes that:

1. **Plan**: gross the deposit up for the fee, and top up from what
   you already have, so the *net* lands on target.
2. **Verify**: re-read the position after acting and compare it
   against the target, with the exact shortfall printed if it missed.

```bash
# Nothing staked yet, vault charges a 0.25% deposit fee, target 100:
python3 gross-up.py plan --target 100 --fee-pct 0.25
# gross deposit needed: 100.250627...
# expected read-back:   100

# Position already reads 9.7 against a target of 10, no fee:
python3 gross-up.py plan --target 10 --current 9.7
# gross deposit needed: 0.3

# After acting, verify the read-back (exit 0 = PASS, 1 = FAIL):
python3 gross-up.py verify --target 100 --observed 100.000005 --tolerance 0.001
# verdict: PASS
python3 gross-up.py verify --target 100 --observed 98.0 --fee-pct 0.25
# verdict: FAIL — shortfall 2, gross top-up to fix: 2.005013...
```

## The three patterns this was distilled from

- **The minimum-action rebalance.** A lending position had to be
  re-based to exactly 100 units, but the protocol's minimum action
  size (81) made a small top-up impossible — the only route was a
  full withdraw and re-supply of the whole 100. The lesson the `plan`
  mode encodes: when a top-up is smaller than the protocol's minimum
  action, the gross amount is the *whole target*, not the shortfall.
  Check your protocol's minimum before choosing which.
- **The vault-fee gross-up.** A boosted vault charged a 0.25%
  deposit fee, taken in shares. Depositing 100 flat would have landed
  at 99.75. Grossing up to 100.250627 landed the read-back position
  at **100.000005** — the `verify` example above is that read-back.
- **The mint shortfall top-up.** A cross-chain mint credited 9.7
  against a 10 target after its own fees were deducted from the
  payment. The fix was a separate exact-output purchase of the 0.3
  difference — the `plan --current 9.7` case. The mint wasn't broken;
  its fees were simply never in the plan.

In all three, the amount that mattered was the **read-back**, not the
amount sent. That is why the verifier exists: an accepted transaction
is not a landed position.

## Read-only, by design

This tool **cannot move funds**. There is no signing code, no sending
code, no key loading, no wallet file handling — nothing. You read
your current position from the protocol yourself (your wallet UI, a
block explorer, your own read-only script against an address like
`0x0000000000000000000000000000000000000000` — a placeholder, use
YOUR_WALLET), feed the number to `plan`, act with whatever tool you
trust, then feed the new read-back to `verify`. The calculator and
the checker are the product; custody stays yours.

All arithmetic is `Decimal`, end to end — binary floats do not get a
vote on whether you landed on 100.

## Honest limits

- The fee model is a single deposit fee in percent. Protocols that
  charge on withdrawal, or in a second asset, or via share-price
  dilution rather than a fee, need the fee expressed as the
  equivalent deposit-side percentage first — or a different tool.
- `expected read-back` assumes the position's conversion rate doesn't
  move between planning and acting. On a levered or looping vault the
  rate *can* move — which is exactly what `verify` is for.
- Exchange-side shortfalls (a withdrawal that arrives light) are
  handled by the same top-up maths, but only after the funds land:
  plan against the **received** current position, not the sent one.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Fixture tests cover the three patterns above (fee gross-up landing
exactly, no-fee top-up, minimum-style full-amount sizing), the
verifier's PASS/FAIL/shortfall outputs and exit codes — plus scrub
tests asserting the source contains no signing/sending/key code and
no address-shaped literals at all.

## License

MIT — see `LICENSE`.

---
<!-- manteclaw-funnel -->
**More from Manteclaw:** free MCP server with 100 tools (no API key) — add `https://manteclaw-mcp-lite.fly.dev/mcp` to your MCP client. Paid per-call x402 APIs (signed receipts, five chains): https://manteclaw-x402.fly.dev/ · Offline dev-tool bundles: [Solana Toolkit](https://payhip.com/b/J8Cjf) and more at https://payhip.com/Manteclaw
