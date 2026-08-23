"""
Hand-built retry with exponential backoff + jitter.

Design based on the AWS/Google guidance on exponential
backoff with "full jitter" to avoid retry storms when many clients
back off in lockstep.
"""

import random
import time
from functools import wraps


class RetryExhaustedError(Exception):
    """Raised when all retry attempts are used up without success."""
    pass


def retry_with_backoff(
    max_attempts: int = 5,
    base_delay: float = 0.2,
    max_delay: float = 5.0,
    retryable_exceptions: tuple = (Exception,),
):
    """
    Decorator that retries a function call with exponential backoff
    and full jitter on failure.

    delay = random.uniform(0, min(max_delay, base_delay * 2 ** attempt))

    Args:
        max_attempts: total attempts including the first (non-retry) call.
        base_delay: starting delay in seconds before the first retry.
        max_delay: upper bound on any single delay, so backoff doesn't
            grow unbounded.
        retryable_exceptions: exception types worth retrying on. Anything
            else propagates immediately (no point retrying a bug).
    """

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except retryable_exceptions as exc:
                    last_exception = exc
                    if attempt == max_attempts - 1:
                        break

                    delay = random.uniform(0, min(max_delay, base_delay * (2 ** attempt)))
                    print(
                        f"[retry] attempt {attempt + 1}/{max_attempts} failed "
                        f"({exc}); retrying in {delay:.2f}s"
                    )
                    time.sleep(delay)

            raise RetryExhaustedError(
                f"All {max_attempts} attempts failed. Last error: {last_exception}"
            ) from last_exception

        return wrapper

    return decorator