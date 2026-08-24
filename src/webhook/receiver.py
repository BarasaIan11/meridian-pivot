"""
Event check-in kiosk service -- ASYNC model (Day 4/5 pivot, Solstice Events Co.)

Replaces src/sync/checkin_service.py per the pivot: the badge-printer
vendor's synchronous API is being deprecated. This service now:
  - Publishes a print request onto the vendor's message queue
    (POST /queue/print) instead of blocking on a print call.
  - Immediately returns a PENDING state -- the UI can no longer show
    "Checked In" the instant the button is pressed.
  - Exposes its own webhook endpoint to receive the vendor's callback
    once the print job actually completes.
  - Only transitions an attendee to "checked_in" once that webhook
    confirms success.

Duplicate-scan protection under the new model:
  - An attendee already "checked_in" -> rescanning returns that state,
    no new job is published.
  - An attendee already "pending" (a job is in flight) -> rescanning
    returns "pending", no SECOND job is published for the same
    attendee. This is what stops duplicate-scan from producing
    duplicate print jobs now that printing isn't instant.
  - Confirmations may arrive out of order across DIFFERENT attendees'
    jobs -- this is safe by construction, because each webhook is
    matched to a specific job_id tied to a specific attendee, not
    processed by arrival sequence.
  - The vendor may redeliver the same webhook -- processed_job_ids
    makes webhook handling idempotent, so a duplicate delivery for an
    already-processed job is a safe no-op.

Run with: python receiver.py
(assumes tests/mock_print_queue_vendor.py is running on :9200)
"""

import os
import threading
import uuid

import requests
from flask import Flask, jsonify, request

from verify import verify_signature

app = Flask(__name__)

QUEUE_VENDOR_URL = os.environ.get("QUEUE_VENDOR_URL", "http://localhost:9200")
OUR_WEBHOOK_URL = os.environ.get("OUR_WEBHOOK_URL", "http://localhost:8200/webhook/print-complete")
PUBLISH_TIMEOUT_SECONDS = 5

_attendee_state = {}
_processed_job_ids = set()
_lock = threading.Lock()


@app.route("/checkin", methods=["POST"])
def checkin():
    payload = request.get_json(force=True)
    attendee_id = payload.get("attendee_id")

    if not attendee_id:
        return jsonify({"error": "missing attendee_id"}), 400

    with _lock:
        state = _attendee_state.get(attendee_id)

        if state and state["status"] == "checked_in":
            return jsonify({
                "attendee_id": attendee_id,
                "status": "already_checked_in",
                "message": "Already Checked In -- no badge reprinted",
            }), 200

        if state and state["status"] == "pending":
            return jsonify({
                "attendee_id": attendee_id,
                "status": "pending",
                "message": "Badge already printing -- please wait",
                "job_id": state["job_id"],
            }), 200

        job_id = str(uuid.uuid4())
        _attendee_state[attendee_id] = {"status": "pending", "job_id": job_id}

    try:
        response = requests.post(
            f"{QUEUE_VENDOR_URL}/queue/print",
            json={
                "job_id": job_id,
                "attendee_id": attendee_id,
                "callback_url": OUR_WEBHOOK_URL,
            },
            timeout=PUBLISH_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        with _lock:
            _attendee_state[attendee_id] = {"status": "failed", "job_id": None}
        return jsonify({
            "attendee_id": attendee_id,
            "status": "failed",
            "message": f"Could not queue print job: {exc}",
        }), 502

    return jsonify({
        "attendee_id": attendee_id,
        "status": "pending",
        "message": "Pending -- badge is printing",
        "job_id": job_id,
    }), 202


@app.route("/webhook/print-complete", methods=["POST"])
def print_complete():
    raw_body = request.get_data()
    signature = request.headers.get("X-Signature", "")

    if not verify_signature(raw_body, signature):
        return jsonify({"error": "invalid signature"}), 401

    payload = request.get_json(force=True)
    job_id = payload.get("job_id")
    attendee_id = payload.get("attendee_id")
    vendor_status = payload.get("status")

    with _lock:
        if job_id in _processed_job_ids:
            return jsonify({"message": "already processed"}), 200

        state = _attendee_state.get(attendee_id)
        if state is None or state.get("job_id") != job_id:
            _processed_job_ids.add(job_id)
            return jsonify({"message": "ignored -- stale or mismatched job"}), 200

        _processed_job_ids.add(job_id)
        state["status"] = "checked_in" if vendor_status == "success" else "failed"

    return jsonify({"message": "processed"}), 200


@app.route("/status/<attendee_id>")
def status(attendee_id):
    with _lock:
        state = _attendee_state.get(attendee_id)
    if state is None:
        return jsonify({"attendee_id": attendee_id, "status": "not_started"}), 200
    return jsonify({"attendee_id": attendee_id, "status": state["status"]}), 200


if __name__ == "__main__":
    app.run(port=8200, debug=False)