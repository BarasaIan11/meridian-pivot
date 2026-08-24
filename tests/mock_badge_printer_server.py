"""
Standalone mock badge-printer vendor HTTP server (SYNCHRONOUS model,
pre-pivot) for local dev/testing of the Day 3 original spec.

Run with: python tests/mock_badge_printer_server.py
Serves on http://localhost:9100

Endpoint: POST /print {"attendee_id": "..."} -> blocks briefly (as a
real printer would) then returns {"status": "success", "job_id": "..."}
or a failure, synchronously in the same HTTP response.

Fails ~10% of the time to mimic real-world printer flakiness, and
takes 0.3-0.8s to respond to mimic actual print time.
"""

import random
import time
import uuid

from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route("/print", methods=["POST"])
def print_badge():
    payload = request.get_json(force=True)
    attendee_id = payload.get("attendee_id")

    if not attendee_id:
        return jsonify({"error": "missing attendee_id"}), 400

    # Simulate real print time
    time.sleep(random.uniform(0.3, 0.8))

    if random.random() < 0.10:
        return jsonify({"status": "failed", "error": "printer jam"}), 500

    return jsonify({
        "status": "success",
        "job_id": str(uuid.uuid4()),
        "attendee_id": attendee_id,
    }), 200


if __name__ == "__main__":
    app.run(port=9100, debug=False)