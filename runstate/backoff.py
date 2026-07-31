"""Retry scheduling for jobs that talk to rate-limited APIs."""
from __future__ import annotations

import random
from dataclasses import dataclass

# Statuses worth retrying. 429 is a rate limit, 5xx is the server's problem.
# 451 is deliberately absent: it is a legal block and will never succeed.
RETRYABLE = frozenset({408, 425, 429, 500, 502, 503, 504})
TERMINAL = frozenset({400, 401, 403, 404, 451})


@dataclass(frozen=True)
class Policy:
    """How aggressively to retry.

    base      seconds before the first retry
    factor    multiplier applied per attempt
    max_delay hard ceiling, so a long run never parks for an hour
    attempts  total tries including the first
    """

    base: float = 1.0
    factor: float = 2.0
    max_delay: float = 60.0
    attempts: int = 6

    def __post_init__(self) -> None:
        if self.base <= 0:
            raise ValueError("base must be positive")
        if self.factor < 1:
            raise ValueError("factor must be >= 1")
        if self.max_delay < self.base:
            raise ValueError("max_delay must be >= base")
        if self.attempts < 1:
            raise ValueError("attempts must be >= 1")


def should_retry(status: int, attempt: int, policy: Policy) -> bool:
    """True when `status` is worth another try and attempts remain.

    Anything not explicitly retryable is treated as terminal. Guessing
    optimistically on an unknown status just burns the attempt budget.
    """
    if attempt >= policy.attempts:
        return False
    return status in RETRYABLE


def delay_for(attempt: int, policy: Policy, retry_after: float | None = None) -> float:
    """Seconds to sleep before `attempt` (1-indexed).

    A server-supplied Retry-After always wins, clamped to max_delay so a
    hostile or broken header cannot stall the run. Otherwise exponential
    growth with full jitter, which spreads out a fleet of workers that all
    got rate limited on the same tick.
    """
    if attempt < 1:
        raise ValueError("attempt is 1-indexed")

    if retry_after is not None:
        return min(max(retry_after, 0.0), policy.max_delay)

    window = min(policy.base * (policy.factor ** (attempt - 1)), policy.max_delay)
    return random.uniform(0.0, window)
