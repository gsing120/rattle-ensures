"""Token expiry with stated contracts. Times are Unix seconds."""

from rattle_ensures import ensures, requires


@requires(lambda expires_at, now: expires_at >= 0 and now >= 0)
@ensures(lambda result, expires_at, now: result == (now >= expires_at))
def is_expired(expires_at: int, now: int) -> bool:
    """True once now reaches expires_at. The boundary counts as expired."""
    return now >= expires_at


@requires(lambda expires_at, now: expires_at >= 0 and now >= 0)
@ensures(lambda result, expires_at, now: result == max(0, expires_at - now))
@ensures(lambda result, expires_at, now: result >= 0)
def seconds_until_expiry(expires_at: int, now: int) -> int:
    """Seconds left before expiry, never negative."""
    return max(0, expires_at - now)
