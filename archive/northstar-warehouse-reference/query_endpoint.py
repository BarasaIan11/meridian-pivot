"""
Query endpoint for cached stock data (Day 3 original spec).

Exposes GET /stock/<sku> against the StockCache that poller.py keeps
updated in the background. Running this file starts BOTH the poller
(background thread) and this Flask API in one process -- in a real
deployment these could be split into separate services sharing a
backend like Redis, but for the sprint's original spec they're one
deployable unit.

Run with: python query_endpoint.py
(assumes tests/mock_warehouse_server.py is already running on :9000,
 or WAREHOUSE_BASE_URL points somewhere real)
"""

import threading

from flask import Flask, jsonify

from cache import StockCache
from poller import run_polling_loop, POLL_INTERVAL_SECONDS

app = Flask(__name__)
cache = StockCache()

STALE_THRESHOLD_SECONDS = POLL_INTERVAL_SECONDS * 2  # 2 missed cycles = stale


@app.route("/stock/<sku>")
def get_stock(sku):
    entry = cache.get_stock(sku)

    if entry is None:
        return jsonify({"error": f"no cached data yet for '{sku}'"}), 404

    age = cache.age_seconds(sku)
    is_stale = age is not None and age > STALE_THRESHOLD_SECONDS

    return jsonify({
        "sku": entry.sku,
        "stock": entry.stock,
        "cache_age_seconds": round(age, 1) if age is not None else None,
        "stale": is_stale,
    }), 200


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "cached_skus": cache.all_skus(),
    }), 200


def start_background_poller():
    poller_thread = threading.Thread(
        target=run_polling_loop, args=(cache,), daemon=True
    )
    poller_thread.start()


if __name__ == "__main__":
    start_background_poller()
    app.run(port=8000, debug=False)