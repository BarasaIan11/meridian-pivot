"""
Standalone mock warehouse HTTP server for local dev/testing of the
Day 3 polling service (src/polling/) against something real over the
network, rather than an in-process stub.

Run with: python tests/mock_warehouse_server.py
Serves on http://localhost:9000

Endpoint: GET /stock/<sku> -> {"sku": ..., "stock": ...}
Fails ~10% of requests with a 503 to mimic occasional real-world
flakiness, so the poller's error handling gets exercised too.
"""

import random
from flask import Flask, jsonify

app = Flask(__name__)

_STOCK = {
    "SKU-1001": 42,
    "SKU-1002": 0,
    "SKU-1003": 17,
}


@app.route("/stock/<sku>")
def get_stock(sku):
    if random.random() < 0.10:
        return jsonify({"error": "warehouse system temporarily unavailable"}), 503

    if sku not in _STOCK:
        return jsonify({"error": f"unknown sku '{sku}'"}), 404

    return jsonify({"sku": sku, "stock": _STOCK[sku]}), 200


if __name__ == "__main__":
    app.run(port=9000, debug=False)