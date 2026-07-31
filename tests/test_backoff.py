import random

import pytest

from runstate import Policy, delay_for, should_retry


def test_rate_limit_is_retryable():
    assert should_retry(429, attempt=1, policy=Policy())


def test_legal_block_is_not_retryable():
    # 451 never resolves by waiting, so it must not eat the attempt budget.
    assert not should_retry(451, attempt=1, policy=Policy())


def test_unknown_status_is_treated_as_terminal():
    assert not should_retry(418, attempt=1, policy=Policy())


def test_stops_once_attempts_are_exhausted():
    policy = Policy(attempts=3)
    assert should_retry(503, attempt=2, policy=policy)
    assert not should_retry(503, attempt=3, policy=policy)


def test_delay_never_exceeds_the_cap():
    policy = Policy(base=1.0, factor=2.0, max_delay=10.0)
    random.seed(0)
    for attempt in range(1, 20):
        assert 0.0 <= delay_for(attempt, policy) <= policy.max_delay


def test_retry_after_header_wins_but_is_clamped():
    policy = Policy(max_delay=30.0)
    assert delay_for(1, policy, retry_after=5.0) == 5.0
    assert delay_for(1, policy, retry_after=9999.0) == 30.0
    assert delay_for(1, policy, retry_after=-1.0) == 0.0


def test_attempt_is_one_indexed():
    with pytest.raises(ValueError):
        delay_for(0, Policy())


@pytest.mark.parametrize(
    "kwargs",
    [
        {"base": 0},
        {"factor": 0.5},
        {"max_delay": 0.1},
        {"attempts": 0},
    ],
)
def test_policy_rejects_nonsense(kwargs):
    with pytest.raises(ValueError):
        Policy(**kwargs)
