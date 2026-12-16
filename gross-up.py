#!/usr/bin/env python3
"""gross-up.py — land a stake on the exact round number you meant,
net of fees, and prove it afterwards by re-reading the position.

READ-ONLY. This tool contains no signing, sending, or key-handling
code at all. It does two things:

  plan    Given a target net position, a deposit fee %, and your
          current position value, compute the gross deposit (and the
          top-up over what you already have) so the post-deposit
          position reads back as exactly the target.

  verify  Compare an observed position value (one you read back from
          the protocol after acting) against the target and print
          PASS/FAIL with the exact difference — and, on a shortfall,
          the additional gross deposit that would close it.

The maths (fee taken on deposit, in position terms):

  net credited from a gross deposit G at fee f%  =  G * (1 - f/100)
  gross needed for a net shortfall S              =  S / (1 - f/100)

All arithmetic is Decimal; amounts are handled as strings end to end
so nothing is silently rounded by binary floats.

Examples:
  python3 gross-up.py plan --target 100 --fee-pct 0.25
  python3 gross-up.py plan --target 10 --current 9.7 --fee-pct 0
  python3 gross-up.py verify --target 100 --observed 100.000005
  python3 gross-up.py verify --target 100 --observed 98.0 --fee-pct 0.25
"""

import argparse
import sys
from decimal import Decimal, InvalidOperation


def dec(text, what):
    try:
        return Decimal(text)
    except InvalidOperation:
        raise SystemExit("gross-up: %s is not a number: %r" % (what, text))


def gross_for_net(net_shortfall, fee_pct):
    """Gross deposit whose net-of-fee credit equals `net_shortfall`."""
    if net_shortfall <= 0:
        return Decimal("0")
    keep = Decimal("1") - fee_pct / Decimal("100")
    if keep <= 0:
        raise SystemExit("gross-up: fee-pct must be below 100")
    return net_shortfall / keep


def plan(target, current, fee_pct):
    shortfall = target - current
    gross = gross_for_net(shortfall, fee_pct)
    return {
        "target": target,
        "current": current,
        "net_shortfall": shortfall,
        "fee_pct": fee_pct,
        "gross_deposit": gross,
        "expected_readback": current + gross * (Decimal("1")
                                                - fee_pct / Decimal("100")),
    }


def verify(target, observed, fee_pct, tolerance):
    diff = observed - target
    ok = abs(diff) <= tolerance
    top_up = Decimal("0") if diff >= 0 else gross_for_net(-diff, fee_pct)
    return {"ok": ok, "diff": diff, "gross_top_up": top_up}


def fmt(d):
    """Plain decimal string, trailing zeros trimmed, no exponent."""
    s = format(d.normalize(), "f") if d != 0 else "0"
    return s


def cmd_plan(args):
    target = dec(args.target, "target")
    current = dec(args.current, "current")
    fee = dec(args.fee_pct, "fee-pct")
    p = plan(target, current, fee)
    print("target position:      %s" % fmt(p["target"]))
    print("current position:     %s" % fmt(p["current"]))
    print("net shortfall:        %s" % fmt(p["net_shortfall"]))
    print("deposit fee:          %s%%" % fmt(p["fee_pct"]))
    if p["net_shortfall"] <= 0:
        print("gross deposit needed: 0 (already at or above target)")
    else:
        print("gross deposit needed: %s" % fmt(p["gross_deposit"]))
    print("expected read-back:   %s" % fmt(p["expected_readback"]))
    return 0


def cmd_verify(args):
    target = dec(args.target, "target")
    observed = dec(args.observed, "observed")
    fee = dec(args.fee_pct, "fee-pct")
    tol = dec(args.tolerance, "tolerance")
    v = verify(target, observed, fee, tol)
    print("target:               %s" % fmt(target))
    print("observed:             %s" % fmt(observed))
    print("difference:           %s" % fmt(v["diff"]))
    if v["ok"]:
        print("verdict:              PASS (within tolerance %s)" % fmt(tol))
        return 0
    print("verdict:              FAIL")
    if v["diff"] < 0:
        print("shortfall:            %s" % fmt(-v["diff"]))
        print("gross top-up to fix:  %s (at %s%% deposit fee)"
              % (fmt(v["gross_top_up"]), fmt(fee)))
    else:
        print("over target by:       %s" % fmt(v["diff"]))
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Exact-net stake sizing + read-back verification. "
                    "Read-only: no signing, no sending, no keys.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan", help="compute the gross deposit for a target")
    p.add_argument("--target", required=True)
    p.add_argument("--current", default="0",
                   help="current position value (default 0)")
    p.add_argument("--fee-pct", default="0",
                   help="deposit fee in percent (default 0)")
    p.set_defaults(func=cmd_plan)

    v = sub.add_parser("verify", help="check an observed position vs target")
    v.add_argument("--target", required=True)
    v.add_argument("--observed", required=True,
                   help="position value read back after acting")
    v.add_argument("--fee-pct", default="0",
                   help="deposit fee in percent, for the top-up figure")
    v.add_argument("--tolerance", default="0.000001",
                   help="allowed absolute difference (default 0.000001)")
    v.set_defaults(func=cmd_verify)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
