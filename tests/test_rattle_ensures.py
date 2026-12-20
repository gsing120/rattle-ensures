import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rattle_ensures import ContractViolation, ensures, requires
from rattle_ensures.cli import main
from rattle_ensures.scanner import scan_path


@requires(lambda balance, amount: 0 < amount <= balance, "amount must be covered")
@ensures(lambda result, balance, amount: result == balance - amount)
def transfer(balance, amount):
    return balance - amount


@ensures(lambda result, x: result > 0)
def broken(x):
    return -x


class RuntimeContractTests(unittest.TestCase):
    def test_valid_call_passes(self):
        self.assertEqual(transfer(100, 30), 70)

    def test_requires_violation_names_function_and_clause(self):
        with self.assertRaises(ContractViolation) as ctx:
            transfer(10, 50)
        self.assertEqual(ctx.exception.function, "transfer")
        self.assertEqual(ctx.exception.clause, "requires")
        self.assertIn("amount must be covered", str(ctx.exception))

    def test_ensures_violation(self):
        with self.assertRaises(ContractViolation) as ctx:
            broken(5)
        self.assertEqual(ctx.exception.clause, "ensures")

    def test_kwargs_are_bound_in_parameter_order(self):
        self.assertEqual(transfer(amount=30, balance=100), 70)

    def test_disabled_mode_skips_checks(self):
        with mock.patch.dict(os.environ, {"RATTLE_ENSURES_OFF": "1"}):
            self.assertEqual(transfer(10, 50), -40)
            self.assertEqual(broken(5), -5)


SAMPLE = '''
from rattle_ensures import requires, ensures

@requires(lambda x: x > 0)
def decorated(x):
    return x

def documented(x):
    """Double x.

    Requires: x is a number
    Ensures: result == 2 * x
    """
    return 2 * x

def partial(x):
    """Requires: x is a number"""
    return x

def bare(x):
    return x

def _private(x):
    return x

class Service:
    def method(self, x):
        return x
'''


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        with open(os.path.join(self.tmp.name, "sample.py"), "w") as fh:
            fh.write(SAMPLE)

    def test_coverage_counts_decorator_and_docstring(self):
        report = scan_path(self.tmp.name)
        # decorated, documented, partial, bare, Service.method = 5 public
        self.assertEqual(report["total"], 5)
        self.assertEqual(report["covered"], 2)
        self.assertEqual(report["coverage"], 40.0)
        names = {f["name"] for f in report["uncovered"]}
        self.assertEqual(names, {"partial", "bare", "Service.method"})

    def test_report_lists_only_partial_docstring_contracts(self):
        with open(os.path.join(self.tmp.name, "contract_edges.py"), "w") as fh:
            fh.write('''\
async def post_only(x):
    """Ensures: result == x"""
    return x

@requires(lambda x: x > 0)
def decorated_partial(x):
    """Requires: x is positive"""
    return x
''')
        report = scan_path(self.tmp.name)
        self.assertIn("partial", report)
        self.assertEqual([f["name"] for f in report["partial"]], ["post_only", "partial"])
        self.assertEqual(
            report["partial"],
            [f for f in report["uncovered"] if f["contract"] == "partial-docstring"],
        )

    def test_gate_exit_codes(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["scan", self.tmp.name, "--fail-under", "40"]), 0)
            self.assertEqual(main(["scan", self.tmp.name, "--fail-under", "80"]), 1)
            self.assertEqual(main(["scan", "/nonexistent-path-xyz"]), 2)

    def test_text_summary_counts_partial_docstring_contracts(self):
        with open(os.path.join(self.tmp.name, "post_only.py"), "w") as fh:
            fh.write('''\
async def post_only(x):
    """Ensures: result == x"""
    return x
''')
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["scan", self.tmp.name]), 0)
        summary = out.getvalue().splitlines()[-1]
        self.assertEqual(
            summary,
            "rattle-ensures: 2/6 public functions have contracts "
            "(33.3% coverage, 2 file(s) scanned, 2 partial docstring contract(s))",
        )

    def test_json_output(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["scan", self.tmp.name, "--json"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["coverage"], 40.0)
        self.assertEqual([f["name"] for f in report["partial"]], ["partial"])
        self.assertIn(report["partial"][0], report["uncovered"])


if __name__ == "__main__":
    unittest.main()
