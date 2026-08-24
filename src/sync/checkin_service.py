"""
!!! DEPRECATED as of the Day 4 Pivot Event !!!

This synchronous check-in service is SUPERSEDED by the async
webhook-based model at src/webhook/receiver.py, per Solstice Events'
mandatory pivot: the badge-printer vendor is deprecating the
synchronous print API this service depends on.

Do NOT run this alongside src/webhook/receiver.py in the actual
deliverable -- it is kept in the repo only so the pivot's Scope Delta
Analysis (docs/scope-delta.md) can reference a concrete "before"
implementation. See docs/scope-delta.md for what changed and why.

---

Event check-in kiosk service (Day 3 original spec, Solstice Events Co.)

Flow per the client-role handout:
  
Event check-in kiosk service (Day 3 original spec, Solstice Events Co.)

Flow per the client-role handout:
  - Staff scan an attendee's QR code.
  - App calls the badge-printer vendor SYNCHRONOUSLY via REST API.
  - App waits for the print job's success response before doing
    anything else.
  - "Checked In" is shown on screen only once printing has actually
    succeeded.
  - Must correctly handle at least 3 test attendees, including one
    duplicate-scan case -- an attendee already checked in must NOT
    get a second badge printed.

Duplicate-scan protection is checked BEFORE calling the printer, so a
repeat scan of an already-checked-in attendee short-circuits without
triggering a second print job.

Run with: python checkin_service.py
(assumes tests/mock_badge_printer_server.py is running on :9100)
"""

import os
import threading

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

PRINTER_BASE_URL = os.environ.get("PRINTER_BASE_URL", "http://localhost:9100")
PRINT_TIMEOUT_SECONDS = 5

# attendee_id -> True once successfully checked in (badge printed)
_checked_in = {}
_lock = threading.Lock()


def call_printer_synchronously(attendee_id: str) -> dict:
    """
    Blocking call to the badge-printer vendor. Waits for the print
    job's response before returning -- this IS the synchronous model
    the Day 3 spec requires; there is no pending state here.
    """
    response = requests.post(
        f"{PRINTER_BASE_URL}/print",
        json={"attendee_id": attendee_id},
        timeout=PRINT_TIMEOUT_SECONDS,
    )
    return response.json(), response.status_code


@app.route("/checkin", methods=["POST"])
def checkin():
    payload = request.get_json(force=True)
    attendee_id = payload.get("attendee_id")

    if not attendee_id:
        return jsonify({"error": "missing attendee_id"}), 400

    # Duplicate-scan protection: check BEFORE ever calling the printer,
    # so an already-checked-in attendee never triggers a second print job.
    with _lock:
        if _checked_in.get(attendee_id):
            return jsonify({
                "attendee_id": attendee_id,
                "status": "already_checked_in",
                "message": "Already Checked In -- no badge reprinted",
            }), 200

    # Not yet checked in -- call the printer and BLOCK until it responds,
    # per the synchronous spec. Nothing is shown as "Checked In" until
    # this call actually succeeds.
    try:
        result, status_code = call_printer_synchronously(attendee_id)
    except requests.RequestException as exc:
        return jsonify({
            "attendee_id": attendee_id,
            "status": "print_failed",
            "message": f"Printer unreachable: {exc}",
        }), 502

    if status_code != 200 or result.get("status") != "success":
        # Print failed -- do NOT mark as checked in, so a re-scan can
        # legitimately retry rather than being treated as a duplicate.
        return jsonify({
            "attendee_id": attendee_id,
            "status": "print_failed",
            "message": "Badge printing failed -- not checked in, please rescan",
        }), 502

    with _lock:
        _checked_in[attendee_id] = True

    return jsonify({
        "attendee_id": attendee_id,
        "status": "checked_in",
        "message": "Checked In",
        "print_job_id": result.get("job_id"),
    }), 200


@app.route("/status/<attendee_id>")
def status(attendee_id):
    with _lock:
        is_checked_in = _checked_in.get(attendee_id, False)
    return jsonify({"attendee_id": attendee_id, "checked_in": is_checked_in}), 200


if __name__ == "__main__":
    app.run(port=8100, debug=False)