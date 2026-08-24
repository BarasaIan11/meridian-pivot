# The Meridian Pivot

_A 1-week industry simulation. Client: Solstice Events Co. — a
multi-day tech conference's event check-in kiosk service, built solo,
then pivoted mid-sprint from a synchronous badge-print call to an
async message-queue + webhook model with no deadline extension._

## Assigned tool (Day 1–2): Serverless Functions + Retry/Backoff

> Note: an earlier version of this repo was built against a different
> assumed client (Northstar Retail Co., a warehouse inventory service)
> based on the course overview's example scenario. That work is
> preserved at `archive/northstar-warehouse-reference/` once the real
> Day 4 Pivot Event handout revealed the actual assigned client is
> Solstice Events. See `docs/blocker-journal.md` for the full story.

## Project layout

meridian-pivot/
├── README.md
├── .gitignore
├── requirements.txt
│
├── prototype/ # Day 1-2: solo retry/backoff work (Assignment 1)
│ ├── retry_backoff.py # Hand-built exponential backoff + jitter
│ ├── simulate_failure.py # Flaky operation to test retry logic against
│ ├── serverless_handler.py # Serverless-function half of the assigned tool
│ └── test_retry_backoff.py # pytest coverage
│
├── src/ # Day 3 onward: the real Solstice Events service
│ ├── sync/ # Day 3 — original spec (DEPRECATED post-pivot)
│ │ └── checkin_service.py # Synchronous badge-print call; do not run post-pivot
│ └── webhook/ # Day 4/5 — post-pivot spec (current)
│ ├── receiver.py # Async check-in: queue publish + webhook receiver
│ └── verify.py # HMAC webhook signature verification
│
├── docs/
│ ├── blocker-journal.md # Assignment 1 (+ scenario-correction addendum)
│ ├── scope-delta.md # Assignment 2 — complete
│ └── adaptability-index.md # Assignment 3 (confidential)
│
├── tests/
│ ├── mock_badge_printer_server.py # Sync vendor mock (pre-pivot, paired with src/sync)
│ └── mock_print_queue_vendor.py # Async vendor mock (post-pivot, paired with src/webhook)
│
└── archive/
└── northstar-warehouse-reference/ # Superseded false-start (see note above)

## Status

- [x] **Assignment 1** — prototype + Blocker Journal (`prototype/`, `docs/blocker-journal.md`)
- [x] **Assignment 2** — Day 3 sync service (deprecated), Day 4 pivot to `src/webhook/`, `docs/scope-delta.md` complete
- [ ] **Assignment 3** — `docs/adaptability-index.md` (confidential — do not commit real peer content here)

### Running the prototype (Assignment 1) locally

pip install -r requirements.txt
cd prototype
functions-framework --target=check_stock --source=serverless_handler.py --debug

in another shell:

curl "http://localhost:8080/?sku=SKU-1001"

### Running the current check-in kiosk service (post-pivot, `src/webhook/`)

pip install -r requirements.txt

Terminal 1 — mock vendor (async queue + webhook callback)

python tests/mock_print_queue_vendor.py

Terminal 2 — the check-in service

cd src/webhook
python receiver.py

Terminal 3 — try it

curl -X POST http://localhost:8200/checkin
-H "Content-Type: application/json"
-d '{"attendee_id":"ATT-001"}'

-> "pending" immediately

curl http://localhost:8200/status/ATT-001

-> "checked_in" once the vendor's webhook confirms (~0.3-2.5s later)

### Running the deprecated sync service (reference only — do NOT run alongside src/webhook)

python tests/mock_badge_printer_server.py # Terminal 1
cd src/sync && python checkin_service.py # Terminal 2

### Running tests

pytest prototype/test_retry_backoff.py -v

See `docs/blocker-journal.md` and `docs/scope-delta.md` for the full story of what was built, what broke, and what changed.
