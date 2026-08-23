# The Meridian Pivot — Sprint 2 (Northstar Retail Co.)

A 1-week working simulation: independent learning under pressure, a non-negotiable
mid-sprint pivot, and peer-rated adaptability.

## My assigned unfamiliar tool/concept
**Retry / backoff strategies**

## Structure

```
meridian-pivot/
├── README.md
├── .gitignore
│
├── prototype/                    # Day 1-2: solo retry/backoff work
│   ├── retry_backoff.py          # main implementation
│   ├── simulate_failure.py       # flaky/failing operation to test against
│   └── test_retry_backoff.py     # tests
│
├── src/                           # Day 3 onward: the Northstar service
│   ├── polling/                  # Day 3 — original spec
│   │   ├── poller.py
│   │   ├── cache.py
│   │   └── query_endpoint.py
│   └── webhook/                  # Day 5 — post-pivot spec
│       ├── receiver.py
│       └── verify.py
│
├── docs/
│   ├── blocker-journal.md        # Assignment 1
│   ├── scope-delta.md            # Assignment 2
│   └── adaptability-index.md     # Assignment 3 (gitignored — confidential)
│
└── tests/                         # tests separate from prototype/, if wanted
```

## Naming conventions
- `snake_case` for Python files, `kebab-case` for markdown docs
- Descriptive names, not generic (`retry_backoff.py`, not `main.py`)
- Doc filenames are fixed and map directly to the graded deliverables — don't rename mid-sprint

## Suggested branch flow
```
main
day1-2-retry-backoff
day3-polling-spec
day4-pivot-webhook
day5-refactor-review
```
Merge each into `main` when that phase is done, so the GitHub history visually tracks the 5-day sprint.

## Timeline log

| Day | Status |
|---|---|
| Day 1-2 — Solo Recon (retry/backoff prototype) | in progress |
| Day 3 — Original Build (polling spec) | not started |
| Day 4 — The Pivot (webhook push) | not started |
| Day 5 — Refactor & Review | not started |
