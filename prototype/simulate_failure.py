"""
Simulated flaky operation for testing retry/backoff against.

Standing in for Northstar's real warehouse stock API: deliberately
unreliable, failing a configurable fraction of the time and
occasionally responding slowly, so retry/backoff logic has something
real to react to instead of always succeeding on the first try.
"""

import random
import time


class WarehouseAPIError(Exception):
    """Raised when the simulated warehouse API 'fails' a request."""
    pass


class WarehouseAPITimeout(WarehouseAPIError):
    """Raised when the simulated warehouse API is simulated as too slow."""
    pass


# In-memory fake stock table
_STOCK = {
    "SKU-1001": 42,
    "SKU-1002": 0,
    "SKU-1003": 17,
}


def get_stock_level(sku: str, failure_rate: float = 0.5, timeout_rate: float = 0.15) -> int:
    """
    Simulates calling Northstar's warehouse API for a stock level.

    Randomly raises WarehouseAPIError or WarehouseAPITimeout to mimic
    a real, unreliable upstream service. Callers are expected to wrap
    this in retry/backoff logic rather than assume success.
    """
    roll = random.random()

    if roll < timeout_rate:
        # Simulate a slow/hanging response
        time.sleep(0.3)
        raise WarehouseAPITimeout(f"Warehouse API timed out fetching {sku}")

    if roll < timeout_rate + failure_rate:
        raise WarehouseAPIError(f"Warehouse API returned 503 for {sku}")

    if sku not in _STOCK:
        raise KeyError(f"Unknown SKU: {sku}")

    return _STOCK[sku]