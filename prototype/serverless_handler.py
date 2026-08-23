"""
Serverless function entrypoint (Google Cloud Functions Framework style).

Exposes an HTTP-triggered function: GET /?sku=SKU-1001

Run locally with:
    functions-framework --target=check_stock --source=serverless_handler.py --debug

This mirrors how the function would be deployed to Cloud Functions/
Cloud Run — same handler signature, same event model — but runs on
localhost with no cloud account needed, which is what makes it usable
for a hard-time-boxed learning exercise.
"""

import flask
import functions_framework

from simulate_failure import get_stock_level, WarehouseAPIError, WarehouseAPITimeout
from retry_backoff import retry_with_backoff, RetryExhaustedError


@retry_with_backoff(
    max_attempts=4,
    base_delay=0.2,
    max_delay=2.0,
    retryable_exceptions=(WarehouseAPIError, WarehouseAPITimeout),
)
def fetch_stock_with_retry(sku: str) -> int:
    return get_stock_level(sku)


@functions_framework.http
def check_stock(request: flask.Request):
    """
    HTTP-triggered serverless function.

    Query param: sku (e.g. ?sku=SKU-1001)
    Returns JSON: {"sku": ..., "stock": ...} on success,
    or an error payload with an appropriate status code.
    """
    sku = request.args.get("sku")
    if not sku:
        return flask.jsonify({"error": "missing required query param 'sku'"}), 400

    try:
        stock = fetch_stock_with_retry(sku)
    except KeyError:
        return flask.jsonify({"error": f"unknown sku '{sku}'"}), 404
    except RetryExhaustedError as exc:
        return flask.jsonify({"error": "warehouse API unavailable", "detail": str(exc)}), 503

    return flask.jsonify({"sku": sku, "stock": stock}), 200