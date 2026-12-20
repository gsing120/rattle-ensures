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

    def test_requires_receives_omitted_positional_default(self):
        @requires(lambda value, limit: value <= limit)
        def bounded(value, limit=10):
            return value

        self.assertEqual(bounded(5), 5)
        self.assertEqual(bounded(value=5), 5)
        self.assertEqual(bounded(5, 6), 5)
        with self.assertRaises(ContractViolation) as ctx:
            bounded(11)
        self.assertEqual(ctx.exception.clause, "requires")
        self.assertNotIn("clause raised", str(ctx.exception))

    def test_ensures_receives_defaults_without_arguments(self):
        @ensures(lambda result, value: result == value)
        def identity(value=7):
            return value

        self.assertEqual(identity(), 7)
        self.assertEqual(identity(value=8), 8)
        self.assertEqual(identity(9), 9)

    def test_contracts_receive_omitted_keyword_only_default(self):
        @requires(lambda value, limit: value <= limit)
        @ensures(lambda result, value, limit: result == value and result <= limit)
        def bounded(value, *, limit=10):
            return value

        self.assertEqual(bounded(5), 5)
        self.assertEqual(bounded(5, limit=6), 5)
        with self.assertRaises(ContractViolation) as ctx:
            bounded(11)
        self.assertEqual(ctx.exception.clause, "requires")
        self.assertNotIn("clause raised", str(ctx.exception))

    def test_empty_variadic_keywords_do_not_reach_predicates(self):
        @requires(lambda value: value > 0)
        @ensures(lambda result, value: result == value)
        def identity(value, **extras):
            return value

        self.assertEqual(identity(5), 5)

    def test_ensures_rejects_result_using_omitted_default(self):
        @ensures(lambda result, value: result == value)
        def broken_default(value=7):
            return value + 1

        with self.assertRaises(ContractViolation) as ctx:
            broken_default()
        self.assertEqual(ctx.exception.clause, "ensures")
        self.assertNotIn("clause raised", str(ctx.exception))

    def test_positional_variadic_arguments_remain_unpacked(self):
        @requires(lambda *values: all(value > 0 for value in values))
        @ensures(lambda result, *values: result == sum(values))
        def total(*values):
            return sum(values)

        self.assertEqual(total(), 0)
        self.assertEqual(total(1, 2, 3), 6)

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

    def test_gate_exit_codes(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["scan", self.tmp.name, "--fail-under", "40"]), 0)
            self.assertEqual(main(["scan", self.tmp.name, "--fail-under", "80"]), 1)
            self.assertEqual(main(["scan", "/nonexistent-path-xyz"]), 2)

    def test_json_output(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["scan", self.tmp.name, "--json"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["coverage"], 40.0)


if __name__ == "__main__":
    unittest.main()
