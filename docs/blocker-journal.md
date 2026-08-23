# Learning & Blocker Journal — Assignment 1

## Tool: Serverless Functions + Retry/Backoff (hand-built)

### Resources consulted

- Google Cloud Functions Framework docs (local dev / functions-framework for Python)
- AWS Architecture Blog: "Exponential Backoff and Jitter" — source for the
  "full jitter" formula used in `retry_backoff.py`
  (`random.uniform(0, min(max_delay, base_delay * 2**attempt))`)
- Python `functools.wraps` docs, to make sure the decorator preserved
  the wrapped function's metadata

### What I understood going in vs. what I actually had to learn

Going in, I knew "serverless function" conceptually (event in, response
out, no server to manage) but had never written one. I assumed it would
be structurally similar to a normal web route handler — that turned out
to be mostly true for the _handler signature_, but the local dev/runtime
model was the actual new territory (see blockers below).

### Blockers hit

**1. Retryable-exception scoping**
Initial version of `retry_with_backoff` retried on bare `Exception`,
which would also retry on a `KeyError` for an unknown SKU — pointless,
since retrying won't make a nonexistent SKU exist.

- _Fix:_ narrowed `retryable_exceptions` to only
  `(WarehouseAPIError, WarehouseAPITimeout)` at the call site, letting
  `KeyError` propagate immediately and get mapped to a 404 instead of
  wasting retry attempts.

**2. Jitter formula sanity-check**
First implementation used `base_delay * attempt` (linear) by mistake
instead of `base_delay * 2**attempt` (exponential) — the delays barely
grew across attempts under manual testing. Re-read the AWS
backoff/jitter writeup, corrected to true exponential growth, and
added `max_delay` as a ceiling so the delay can't run away on later
attempts.

**3. Confirming retries actually fire**
Needed to visually confirm the decorator was retrying rather than
just happening to succeed on the first try (the mock API's failure
rate is random). Added a `print()` inside the retry loop as a manual
debug aid — visible in terminal output as
`[retry] attempt 1/4 failed (...); retrying in 0.12s` during real runs.

### Result

Local endpoint verified working for: normal stock lookup, zero-stock
SKU, unknown SKU (404), and missing query param (400). Retries were
observed absorbing the simulated API's injected failures without
surfacing errors to the caller.

### Time-box

Target: 4 hours. Actual: ~3.5 hours.
