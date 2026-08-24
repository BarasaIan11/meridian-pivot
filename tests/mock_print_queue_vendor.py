"""
Standalone mock badge-printer vendor -- ASYNC model (post-pivot).

Simulates the new contract from the pivot: instead of a blocking
POST /print, the vendor now accepts a queued print request and
confirms completion later via a webhook callback to a caller-supplied
URL. This mirrors "publish onto the vendor's message queue" closely
enough for local dev without needing a real broker (SQS/RabbitMQ) --
the in-process background thread stands in for the vendor's own
queue consumer.

Run with: python tests/mock_print_queue_vendor.py
Serves on http://localhost:9200

Endpoint: POST /queue/print
  Body: {"job_id": "...", "attendee_id": "...", "callback_url": "..."}
  Returns immediately: {"status": "queued", "job_id": "..."} (202)

Behavior of the background "worker":
  - Waits a RANDOM delay (0.3-2.5s) before completing each job, so
    jobs queued in order may complete OUT OF ORDER -- this is
    deliberate, to exercise the same real-world condition called out
    in the pivot handout.
  - ~10% of jobs simulate a print failure.
  - ~15% of jobs simulate the vendor redelivering the webhook (sends
    the callback twice), to exercise idempotent handling on the
    receiver side -- real webhook providers do this.
  - Every callback payload is HMAC-signed (X-Signature header) using
    the shared secret, so the receiver can verify authenticity.
"""

import hashlib
import hmac
import json
import os
import random
import threading
import time

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "solstice-shared-secret-dev-only")


def sign_payload(payload_bytes: bytes, secret: str) -> str:
    """
    HMAC-SHA256 signature over the raw request body, hex-encoded.
    Self-contained here (not imported from src/webhook/verify.py)
    because this file simulates a THIRD-PARTY vendor system -- it
    would never actually share code with our service in real life.
    """
    return hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()


def _process_job(job_id: str, attendee_id: str, callback_url: str) -> None:
    delay = random.uniform(0.3, 2.5)
    time.sleep(delay)

    status = "failed" if random.random() < 0.10 else "success"
    payload = {"job_id": job_id, "attendee_id": attendee_id, "status": status}

    _deliver_webhook(callback_url, payload)

    # Occasionally simulate the vendor redelivering the same webhook
    # (duplicate delivery) -- real providers do this on ambiguous ACKs.
    if random.random() < 0.15:
        time.sleep(0.2)
        _deliver_webhook(callback_url, payload)


def _deliver_webhook(callback_url: str, payload: dict) -> None:
    body = json.dumps(payload).encode()
    signature = sign_payload(body, WEBHOOK_SECRET)
    try:
        requests.post(
            callback_url,
            data=body,
            headers={"Content-Type": "application/json", "X-Signature": signature},
            timeout=5,
        )
    except requests.RequestException as exc:
        print(f"[vendor] failed to deliver webhook for job {payload['job_id']}: {exc}")


@app.route("/queue/print", methods=["POST"])
def queue_print():
    payload = request.get_json(force=True)
    job_id = payload.get("job_id")
    attendee_id = payload.get("attendee_id")
    callback_url = payload.get("callback_url")

    if not all([job_id, attendee_id, callback_url]):
        return jsonify({"error": "job_id, attendee_id, and callback_url are required"}), 400

    thread = threading.Thread(
        target=_process_job, args=(job_id, attendee_id, callback_url), daemon=True
    )
    thread.start()

    return jsonify({"status": "queued", "job_id": job_id}), 202


if __name__ == "__main__":
    app.run(port=9200, debug=False)