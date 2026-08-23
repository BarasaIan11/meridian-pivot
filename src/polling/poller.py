"""
Polls Northstar's warehouse API on a fixed interval and writes results
into the shared StockCache.

Original Day 3 spec: poll every 5 minutes. POLL_INTERVAL_SECONDS is
configurable via env var so it can be shortened for local testing
without changing code.
"""

import logging
import os
import time

import requests

from cache import StockCache

logging.basicConfig(level=logging.INFO, format="%(asctime)s [poller] %(message)s")
logger = logging.getLogger(__name__)

WAREHOUSE_BASE_URL = os.environ.get("WAREHOUSE_BASE_URL", "http://localhost:9000")
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", 300))  # 5 min default
TRACKED_SKUS = ["SKU-1001", "SKU-1002", "SKU-1003"]
REQUEST_TIMEOUT_SECONDS = 5


def fetch_stock_from_warehouse(sku: str) -> int | None:
    """
    Single HTTP call to the warehouse API for one SKU.
    Returns the stock count, or None if the call failed -- callers
    should treat None as "skip this cycle for this SKU", not crash.
    """
    url = f"{WAREHOUSE_BASE_URL}/stock/{sku}"
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return response.json()["stock"]
    except requests.RequestException as exc:
        logger.warning("Failed to fetch %s: %s", sku, exc)
        return None


def poll_once(cache: StockCache) -> None:
    """One full pass over all tracked SKUs, updating the cache for each success."""
    for sku in TRACKED_SKUS:
        stock = fetch_stock_from_warehouse(sku)
        if stock is not None:
            cache.set_stock(sku, stock)
            logger.info("Updated %s -> %d in stock", sku, stock)
        else:
            logger.info("Skipped %s this cycle (previous cached value retained)", sku)


def run_polling_loop(cache: StockCache, interval_seconds: int = POLL_INTERVAL_SECONDS) -> None:
    """Runs poll_once forever, sleeping interval_seconds between cycles."""
    logger.info(
        "Starting polling loop: every %ds against %s for %s",
        interval_seconds, WAREHOUSE_BASE_URL, TRACKED_SKUS,
    )
    while True:
        poll_once(cache)
        time.sleep(interval_seconds)