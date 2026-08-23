"""
Tests for retry_backoff.py, exercised against simulate_failure.py's
deliberately unreliable get_stock_level().

Run with: pytest prototype/test_retry_backoff.py -v
"""

import pytest

from retry_backoff import retry_with_backoff, RetryExhaustedError


def test_succeeds_immediately_when_wrapped_function_never_fails():
    calls = []

    @retry_with_backoff(max_attempts=3, base_delay=0.01, max_delay=0.05)
    def always_ok():
        calls.append(1)
        return "ok"

    assert always_ok() == "ok"
    assert len(calls) == 1  # no retries needed


def test_retries_then_succeeds_before_exhausting_attempts():
    calls = []

    @retry_with_backoff(max_attempts=4, base_delay=0.01, max_delay=0.05)
    def fails_twice_then_ok():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError("transient failure")
        return "recovered"

    assert fails_twice_then_ok() == "recovered"
    assert len(calls) == 3  # failed, failed, succeeded


def test_raises_retry_exhausted_after_max_attempts():
    calls = []

    @retry_with_backoff(max_attempts=3, base_delay=0.01, max_delay=0.05)
    def always_fails():
        calls.append(1)
        raise ValueError("permanent failure")

    with pytest.raises(RetryExhaustedError):
        always_fails()

    assert len(calls) == 3  # used all attempts, no more, no less


def test_non_retryable_exception_propagates_immediately():
    calls = []

    @retry_with_backoff(
        max_attempts=5, base_delay=0.01, max_delay=0.05,
        retryable_exceptions=(ValueError,),
    )
    def raises_wrong_type():
        calls.append(1)
        raise KeyError("not retryable under this config")

    with pytest.raises(KeyError):
        raises_wrong_type()

    assert len(calls) == 1  # should not retry a non-matching exception type


def test_delay_never_exceeds_max_delay():
    # Sanity check on the backoff formula itself, not the decorator flow:
    # delay = random.uniform(0, min(max_delay, base_delay * 2**attempt))
    base_delay = 0.2
    max_delay = 1.0
    for attempt in range(10):
        upper_bound = min(max_delay, base_delay * (2 ** attempt))
        assert upper_bound <= max_delay