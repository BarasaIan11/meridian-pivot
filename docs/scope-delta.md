# Scope Delta Analysis — Assignment 2

_Solstice Events Co. — Mid-Sprint Pivot (Day 4 → Day 5)_

## 1. Original Spec (Day 3 baseline) — `src/sync/` (now deprecated)

- Staff scan an attendee's QR code.
- App calls the badge-printer vendor **synchronously** via REST API
  (`POST /print`), blocking until the response arrives.
- "Checked In" shown on screen only once printing succeeded.
- Duplicate-scan protection: an already-checked-in attendee gets no
  second print.

## 2. The Pivot (Day 4)

Solstice's badge-printer vendor announced it is deprecating the
synchronous print API with no extension. The kiosk had to move to an
async model: publish a print request onto the vendor's message queue,
receive completion via our own webhook endpoint, and reflect a
**pending** state in the UI until that webhook confirms the job.

## 3. Dropped

- The blocking `POST /print` call and its immediate success/failure
  response (`src/sync/checkin_service.py` — deprecated, not deleted).
- The assumption that "Checked In" can be shown synchronously in the
  same request/response cycle as the scan.
- `tests/mock_badge_printer_server.py` as the active test fixture —
  superseded by `tests/mock_print_queue_vendor.py`.

## 4. Modified

- **State model**: attendee status went from a boolean
  (`checked_in: true/false`) to a three-state model
  (`pending` / `checked_in` / `failed`), since there's now a real gap
  in time between "scan happened" and "badge exists."
- **Duplicate-scan protection**: originally only needed to check "is
  this attendee already checked in?" Now also has to check "is this
  attendee's print job already in flight?" — otherwise two rapid scans
  before the first webhook arrives would queue two print jobs.
- **Error handling on the client-request path**: a failed _publish_
  to the queue now rolls the attendee back to `failed` (not stuck
  `pending` forever) so a rescan can legitimately retry.

## 5. Added

- `src/webhook/receiver.py` — the async check-in service itself.
- `src/webhook/verify.py` — HMAC signature verification, so a forged
  webhook can't fake a "print succeeded" callback. This wasn't a
  concern in the sync model, where our own process controlled the
  entire request lifecycle; it's new attack surface introduced by the
  pivot to an externally-triggered callback.
- `_processed_job_ids` idempotency guard — needed because the vendor
  may redeliver the same webhook, which the sync model never had to
  consider (there was no "delivery" to duplicate).
- `tests/mock_print_queue_vendor.py` — simulates queued jobs
  completing out of order and occasional duplicate webhook delivery,
  so both real-world conditions from the handout are actually
  exercised locally, not just handled in theory.

## 6. Regression Check

- Re-ran the exact Day 3 test case (3 attendees + 1 duplicate scan)
  against the new async service: all 3 attendees reached `checked_in`,
  the duplicate scan while pending did **not** queue a second job, and
  a duplicate scan after completion was correctly rejected. See
  verification output referenced in commit history for
  `src/webhook/receiver.py`.
- `src/sync/checkin_service.py` is marked deprecated (banner added,
  not deleted) and is not run alongside the webhook service — per the
  assignment's non-negotiable rule against parallel old/new code.

## 7. Reprioritized Backlog

- Move `_attendee_state` and `_processed_job_ids` out of in-process
  memory into a persistent store (e.g. Redis) — currently lost on
  restart, which is fine for a kiosk demo but not for a real multi-day
  conference.
- Add a UI-facing polling/SSE mechanism so the kiosk screen can
  reflect the `pending -> checked_in` transition without the staff
  member needing to manually refresh status.
- Add webhook retry/backoff on OUR side for cases where the vendor's
  callback never arrives at all (not just redelivers) — currently a
  permanently-lost webhook leaves an attendee stuck in `pending`
  indefinitely.
