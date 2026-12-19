"""Money movement with stated contracts.

The contract is the part a reviewer trusts. If an AI rewrites the body,
the clauses still say what correct means, and a violation names itself.
"""

from rattle_ensures import ensures, requires


@requires(lambda balance, amount: 0 < amount <= balance, "amount must be positive and covered")
@ensures(lambda result, balance, amount: result == balance - amount)
@ensures(lambda result, balance, amount: result >= 0)
def transfer(balance: int, amount: int) -> int:
    """Move amount out of balance, return the new balance (cents)."""
    return balance - amount


@requires(lambda balance, amount: amount > 0)
@ensures(lambda result, balance, amount: result == balance + amount)
def deposit(balance: int, amount: int) -> int:
    """Add amount to balance, return the new balance (cents)."""
    return balance + amount
