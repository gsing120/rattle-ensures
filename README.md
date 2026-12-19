# rattle-ensures

Requires/ensures contracts for Python, checked at runtime, plus a
scanner that reports which public functions state no contract at all.

## The pain

AI writes a function. It looks plausible. But nothing in the code says
what correct means, so review becomes re-deriving intent from the body,
and the next rewrite can quietly change behaviour nobody specified.

Anthropic's Rattle answers this with contracts and machine-checked
proofs. That is the future, but Rattle is a research preview: not
maintained, not security audited, x86-64 Linux only. `rattle-ensures` takes
the contract half of the idea and makes it usable in Python today.

## Honest limits

Runtime contracts are **not proofs**. They check the inputs that
actually run, in tests and in production. They say nothing about
inputs that never run, and a wrong contract checked faithfully is
still wrong. What they give you: the intent is written down where a
reviewer can approve it, and a violation names the function and the
clause instead of surfacing as a mystery bug downstream.

## Use

```python
from rattle_ensures import requires, ensures

@requires(lambda balance, amount: 0 < amount <= balance,
          "amount must be positive and covered")
@ensures(lambda result, balance, amount: result == balance - amount)
@ensures(lambda result, balance, amount: result >= 0)
def transfer(balance: int, amount: int) -> int:
    return balance - amount
```

- `@requires(predicate)` — precondition. The predicate receives the
  function's own arguments, in parameter order.
- `@ensures(predicate)` — postcondition. The predicate receives
  `(result, *function arguments)`.
- A failed clause raises `ContractViolation` naming the function and
  whether `requires` or `ensures` failed.
- Set `RATTLE_ENSURES_OFF=1` to skip all checks (hot paths, production
  kill switch). The decision is read at call time.

Docstring contracts count too, for code that cannot take a decorator:

```python
def double(x):
    """Double x.

    Requires: x is a number
    Ensures: result == 2 * x
    """
    return 2 * x
```

## Scan for missing contracts

```sh
rattle-ensures scan src/                 # list public functions with no contract
rattle-ensures scan src/ --json          # machine-readable report
rattle-ensures scan src/ --fail-under 80 # CI gate: exit 1 below 80% coverage
```

A public function is covered when it carries a `@requires`, `@ensures`
or `@contract` decorator, or a docstring with both `Requires:` and
`Ensures:` lines. Private functions, nested functions and test files are skipped.
Exit codes: 0 pass, 1 below the gate, 2 bad path.

## GitHub Action

```yaml
- uses: gsing120/rattle-ensures@v1
  with:
    path: src
    fail-under: "80"
```

## Examples

- `examples/money.py` — transfer and deposit with balance contracts
- `examples/token_expiry.py` — expiry boundary stated and checked

## Install

```sh
pip install rattle-ensures
```

Dependency-free, Python 3.10+. MIT licence.

## The rattle-* family

- [rattle-kit](https://github.com/gsing120/rattle-kit): contract-first Rattle project scaffold and templates
- [rattle-ensures](https://github.com/gsing120/rattle-ensures): requires/ensures contracts for Python today
- [rattle-gate](https://github.com/gsing120/rattle-gate): CI gate for security-sensitive PRs
- [skill-scan](https://github.com/gsing120/skill-scan): safety scanner for agent skills
