"""
Thread-safe in-memory stock cache.

The poller writes to this on a schedule; the query endpoint reads
from it on demand. Both run in the same process (poller as a
background thread), so this needs a lock -- it is NOT safe to share
across multiple processes as-is (would need Redis or similar for
that).
"""

import threading
import time
from dataclasses import dataclass


@dataclass
class StockEntry:
    sku: str
    stock: int
    updated_at: float  # epoch seconds, from time.time()


class StockCache:
    def __init__(self):
        self._lock = threading.Lock()
        self._entries: dict[str, StockEntry] = {}

    def set_stock(self, sku: str, stock: int) -> None:
        with self._lock:
            self._entries[sku] = StockEntry(sku=sku, stock=stock, updated_at=time.time())

    def get_stock(self, sku: str) -> StockEntry | None:
        with self._lock:
            return self._entries.get(sku)

    def all_skus(self) -> list[str]:
        with self._lock:
            return list(self._entries.keys())

    def age_seconds(self, sku: str) -> float | None:
        entry = self.get_stock(sku)
        if entry is None:
            return None
        return time.time() - entry.updated_at