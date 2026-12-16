#!/usr/bin/env python3
"""Tests for gross-up.py, on fixture positions and fees modelled on
three real staking operations (amounts only — no addresses, no keys).
"""

import os
import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "gross-up.py"

sys.path.insert(0, str(HERE.parent))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("gross_up", TOOL)
gu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gu)

D = Decimal


class PlanTests(unittest.TestCase):
    def test_vault_fee_gross_up_lands_on_target(self):
        # 100 net target, 0.25% deposit fee, nothing staked yet.
        p = gu.plan(D("100"), D("0"), D("0.25"))
        self.assertEqual(p["gross_deposit"].quantize(D("0.000001")),
                         D("100.250627"))
        # The read-back of that gross deposit is the target, exactly.
        self.assertEqual(p["expected_readback"], D("100"))

    def test_top_up_from_partial_position_no_fee(self):
        # Position reads 9.7 against a target of 10, no deposit fee:
        # the top-up is exactly the 0.3 difference.
        p = gu.plan(D("10"), D("9.7"), D("0"))
        self.assertEqual(p["net_shortfall"], D("0.3"))
        self.assertEqual(p["gross_deposit"], D("0.3"))
        self.assertEqual(p["expected_readback"], D("10"))

    def test_top_up_with_fee(self):
        # 50 already in, target 100, 1% fee: shortfall 50 net needs
        # 50 / 0.99 gross.
        p = gu.plan(D("100"), D("50"), D("1"))
        self.assertEqual(p["gross_deposit"].quantize(D("0.000001")),
                         D("50.505051"))
        self.assertEqual(p["expected_readback"], D("100"))

    def test_already_at_target_needs_nothing(self):
        p = gu.plan(D("100"), D("100"), D("0.25"))
        self.assertEqual(p["gross_deposit"], D("0"))

    def test_zero_fee_is_identity(self):
        p = gu.plan(D("250"), D("0"), D("0"))
        self.assertEqual(p["gross_deposit"], D("250"))


class VerifyTests(unittest.TestCase):
    def test_readback_within_tolerance_passes(self):
        # A real read-back of 100.000005 against a 100 target.
        v = gu.verify(D("100"), D("100.000005"), D("0.25"), D("0.001"))
        self.assertTrue(v["ok"])
        self.assertEqual(v["diff"], D("0.000005"))

    def test_shortfall_fails_with_exact_figure(self):
        v = gu.verify(D("100"), D("98.0"), D("0.25"), D("0.001"))
        self.assertFalse(v["ok"])
        self.assertEqual(v["diff"], D("-2.0"))
        # Closing a 2.0 net shortfall at a 0.25% fee takes 2/0.9975.
        self.assertEqual(v["gross_top_up"].quantize(D("0.000001")),
                         D("2.005013"))

    def test_exact_match_passes(self):
        v = gu.verify(D("10"), D("10"), D("0"), D("0.000001"))
        self.assertTrue(v["ok"])
        self.assertEqual(v["gross_top_up"], D("0"))


class CliTests(unittest.TestCase):
    def run_cli(self, *argv):
        return subprocess.run([sys.executable, str(TOOL), *argv],
                              capture_output=True, text=True)

    def test_cli_plan(self):
        proc = self.run_cli("plan", "--target", "100", "--fee-pct", "0.25")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("100.2506", proc.stdout)
        self.assertIn("expected read-back:   100", proc.stdout)

    def test_cli_verify_pass_exit_0(self):
        proc = self.run_cli("verify", "--target", "100",
                            "--observed", "100.000005",
                            "--tolerance", "0.001")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("PASS", proc.stdout)

    def test_cli_verify_fail_exit_1_with_shortfall(self):
        proc = self.run_cli("verify", "--target", "100",
                            "--observed", "98.0", "--fee-pct", "0.25")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("FAIL", proc.stdout)
        self.assertIn("shortfall:            2", proc.stdout)


class ScrubTests(unittest.TestCase):
    def test_no_signing_sending_or_key_code(self):
        src = TOOL.read_text()
        for banned in ("private_key", "PrivateKey", "sign_transaction",
                       "send_transaction", "send_raw", "mnemonic",
                       "seed_phrase", "keystore", "web3", "eth_account",
                       "from_key", "wallet.json"):
            self.assertNotIn(banned, src)

    def test_no_real_addresses(self):
        src = TOOL.read_text()
        import re
        for m in re.finditer(r"0x[0-9a-fA-F]{40}", src):
            self.fail("address-shaped literal in source: %s" % m.group(0))


if __name__ == "__main__":
    unittest.main()
