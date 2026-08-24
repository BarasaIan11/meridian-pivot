"""
Webhook signature verification for incoming print-completion callbacks.

The vendor signs every webhook payload with HMAC-SHA256 over the raw
request body, sent as the X-Signature header. We verify it before
trusting anything in the payload -- an unsigned or wrongly-signed
"completion" callback should never be able to mark an attendee as
checked in.
"""

import hashlib
import hmac
import os

WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "solstice-shared-secret-dev-only")


def sign_payload(payload_bytes: bytes, secret: str = WEBHOOK_SECRET) -> str:
    """Same signing scheme the vendor uses -- used here for our own tests."""
    return hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()


def verify_signature(payload_bytes: bytes, signature: str, secret: str = WEBHOOK_SECRET) -> bool:
    """
    Constant-time comparison via hmac.compare_digest to avoid leaking
    timing information that could help an attacker forge a valid
    signature byte-by-byte.
    """
    if not signature:
        return False
    expected = sign_payload(payload_bytes, secret)
    return hmac.compare_digest(expected, signature)